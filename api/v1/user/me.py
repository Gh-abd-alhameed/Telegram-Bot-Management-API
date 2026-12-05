"""The account of the authenticated user.

The panel is the only place where a user may change their own account. The
fields that decide what a user may do - the roles, the scope, the
department and the activation state - are managed from the dashboard and
are not part of any request body here.
"""

import html
import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from api.v1.schemas.common import UserInfo
from db.postgres import get_db
from helper.utils import get_password_hash, verify_password
from models.reference import (
    User,
    Permission as table_permission,
    user_roles,
    role_permissions,
)
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import ensure_mutable
from services.unified_authorization import (
    AuthPrincipal,
    get_current_principal,
    require_unified_permission,
)
from core.cache import get_cache


router = APIRouter()

# Identity-embedding cache families. The admin caches nest the user's
# identity (users list, api-key owners, bot owners, dataset owners) and
# the user's own per-user caches nest it as well, so a profile change
# invalidates all of them plus the dashboard aggregates. GET /me is
# deliberately NOT cached: the response varies by credential type
# (auth_type: JWT vs API key) and must always reflect the fresh profile.
_IDENTITY_CACHE_PREFIXES = (
    "list:admin:users",
    "item:admin:users",
    "list:admin:api-keys",
    "item:admin:api-keys",
    "list:admin:telegram-bots",
    "item:admin:telegram-bots",
    "list:admin:datasets",
    "item:admin:datasets",
)


async def _invalidate_identity_caches(user_id: int) -> None:
    """Invalidate every cache that embeds this user's identity plus the
    dashboard aggregates (approved rule: full cross-panel invalidation)."""
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            *_IDENTITY_CACHE_PREFIXES,
            f"list:user:api-keys:{user_id}:",
            f"item:user:api-keys:{user_id}:",
            f"list:user:datasets:{user_id}:",
            f"item:user:datasets:{user_id}:",
            f"list:user:telegram-bots:{user_id}:",
            f"item:user:telegram-bots:{user_id}:",
            "dash:",
        )
    except Exception:
        pass  # graceful degradation


class MeData(BaseModel):
    auth_type: str
    user: UserInfo


class ResponseMe(BaseModel):
    status: int = 200
    message: str = ""
    data: MeData | list[str] | None = None


class EditMyProfile(BaseModel):
    """The body of a profile change.

    Only the display name and the email address can be changed. The
    username identifies the account and is therefore fixed, and the roles,
    the scope, the department and the activation state belong to the
    dashboard.
    """

    name: str | None = Field(default=None, min_length=2, max_length=150)
    email: str | None = Field(default=None, min_length=5, max_length=150)

    @field_validator("name", "email", mode="before")
    @classmethod
    def escape_text(cls, value):
        if isinstance(value, str):
            return html.escape(value.strip())
        return value


class ChangeMyPassword(BaseModel):
    """The body of a password change.

    The old password is required: the user proves that the account is
    really theirs before a new password is set.
    """

    old_password: str = Field(min_length=8, max_length=255)
    new_password: str = Field(
        min_length=8,
        max_length=255,
        description=(
            "Password must be at least 8 characters long, "
            "contain at least one uppercase letter (A-Z), "
            "one lowercase letter (a-z), "
            "one digit (0-9), "
            "and exactly one special character from these: (@$!%*?&). "
            "Example: Strong@123"
        ),
        examples=["Strong@123"],
    )
    confirm_password: str = Field(min_length=8, max_length=255)

    @field_validator("new_password", "confirm_password", mode="before")
    @classmethod
    def check_password_shape(cls, value: str) -> str:
        if isinstance(value, str):
            pattern = (
                r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])"
                r"[A-Za-z\d@$!%*?&]{8,}$"
            )
            if not re.match(pattern, value):
                raise ValueError("Password does not match required conditions.")
        return value


@router.get("/", response_model=ResponseMe)
async def me(
    principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ResponseMe:
    """Return the authenticated user for either a JWT or an API key.

    Not cached (documented exclusion): the payload depends on the
    credential type and must always reflect the fresh profile.
    """
    result = await db.execute(
        select(User)
        .options(
            joinedload(User.scope),
            joinedload(User.department),
            selectinload(User.roles),
        )
        .where(User.id == principal.user.id)
    )
    user = result.unique().scalar_one()

    return ResponseMe(
        status=200,
        message="success",
        data=MeData(
            auth_type=principal.auth_type,
            user=UserInfo.model_validate(user),
        ),
    )


@router.patch("/", response_model=ResponseMe)
async def edit_my_profile(
    item: EditMyProfile,
    principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_user: Annotated[
        User,
        Depends(require_unified_permission(permission_code="user_update")),
    ] = None,
) -> ResponseMe:
    """Change the display name or the email address of the account."""
    result = await db.execute(
        select(User)
        .options(
            joinedload(User.scope),
            joinedload(User.department),
            selectinload(User.roles),
        )
        .where(User.id == principal.user.id)
    )
    user = result.unique().scalar_one()

    # A protected account is frozen even in its own panel: only a system
    # account may change it.
    ensure_mutable(user, current_user, action="update")

    if item.email is not None and item.email != user.email:
        taken = (
            await db.execute(
                select(User.id).where(
                    User.email == item.email,
                    User.id != user.id,
                )
            )
        ).scalar_one_or_none()
        if taken is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This email address is already registered in the system.",
            )

    old_values = {
        "name": user.name,
        "email": user.email,
    }
    if item.name is not None:
        user.name = item.name
    if item.email is not None:
        user.email = item.email

    try:
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=principal.user.id,
            action=AuditAction.USER_UPDATE.value,
            target_resource="users",
            target_id=user.id,
            changes={
                "old": old_values,
                "new": {"name": user.name, "email": user.email},
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e

    # --- Invalidate every cache embedding this user's identity ---
    await _invalidate_identity_caches(principal.user.id)
    # --- End invalidate ---

    return ResponseMe(
        status=200,
        message="Profile updated successfully.",
        data=MeData(
            auth_type=principal.auth_type,
            user=UserInfo.model_validate(user),
        ),
    )


@router.patch("/password", response_model=ResponseMe)
async def change_my_password(
    item: ChangeMyPassword,
    principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_user: Annotated[
        User,
        Depends(require_unified_permission(permission_code="user_password_update")),
    ] = None,
) -> ResponseMe:
    """Change the password of the account.

    The old password is required. The API keys of the account are not
    touched: they are credentials of their own, and the owner decides
    which of them stay alive.
    """
    if item.new_password != item.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="New password and confirmation password do not match.",
        )

    result = await db.execute(
        select(User)
        .options(
            joinedload(User.scope),
            joinedload(User.department),
            selectinload(User.roles),
        )
        .where(User.id == principal.user.id)
    )
    user = result.unique().scalar_one()

    # A protected account cannot rotate its own password either.
    ensure_mutable(user, current_user, action="update")

    if not verify_password(item.old_password, user.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect password",
        )

    user.password = get_password_hash(item.new_password)

    try:
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=principal.user.id,
            action=AuditAction.USER_PASSWORD_CHANGE.value,
            target_resource="users",
            target_id=user.id,
            changes={"new": {"action": "password_changed"}},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e

    # --- Invalidate every cache embedding this user's identity ---
    await _invalidate_identity_caches(principal.user.id)
    # --- End invalidate ---

    return ResponseMe(
        status=200,
        message="Password changed successfully.",
        data=MeData(
            auth_type=principal.auth_type,
            user=UserInfo.model_validate(user),
        ),
    )


@router.get("/permissions")
async def get_permissions_admin(
    db: Annotated[AsyncSession, Depends(get_db)],
    principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
):
    stmt = (
        select(table_permission)
        .join(role_permissions, table_permission.id == role_permissions.c.permission_id)
        .join(user_roles, role_permissions.c.role_id == user_roles.c.role_id)
        .where(user_roles.c.user_id == principal.user.id)
        .distinct()  # لمنع تكرار الصلاحية إذا كانت موجودة في أكثر من دور يمتلكه المشرف
    )
    # 2. تنفيذ الاستعلام (إذا كنت تستخدم AsyncSession)
    result = await db.execute(stmt)
    # 3. استخراج قائمة كائنات الصلاحيات
    user_permissions = result.scalars().all()
    permission_codes = [perm.backend_code for perm in user_permissions]
    return ResponseMe(status=200, message="success", data=permission_codes)