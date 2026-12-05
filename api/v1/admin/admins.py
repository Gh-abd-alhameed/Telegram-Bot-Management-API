"""Administration of dashboard accounts (the ``admins`` table).

These routes are separate from ``api/v1/admin/users.py``: that module manages
end users, while this one manages the people who can log into the dashboard.
"""

import html
import math
import json
import re
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Request, HTTPException, Path, Query, status
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from db.postgres import get_db
from helper.utils import get_password_hash, verify_password
from models.reference import Admin as table_admin, Admin as SQLAlchemyAdmin
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import apply_protection_flag, ensure_mutable
from core.cache import get_cache


router = APIRouter()

# Cache key families for this resource: the paginated list and the single
# item lookups share one invalidation root per family.
CACHE_LIST_PREFIX = "list:admin:admins"
CACHE_ITEM_PREFIX = "item:admin:admins"

PASSWORD_PATTERN = (
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])"
    r"[A-Za-z\d@$!%*?&]{8,}$"
)
USERNAME_PATTERN = r"^(?!.*\.\.)(?!.*_)(?!^\.)(?!.*\.$)[a-z0-9._]+$"
EMAIL_PATTERN = r"^(?!\.)[a-zA-Z0-9._%+-]+(?<!\.)@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"


def _validate_password(value: str) -> str:
    if not re.match(PASSWORD_PATTERN, value):
        raise ValueError(
            "Password must be at least 8 characters long, contain at least "
            "one uppercase letter, one lowercase letter, one digit, and one "
            "special character (@$!%*?&)."
        )
    return value


class DepartmentNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str


class ScopeNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str


class RoleNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role_name: str
    role_key: str
    applies_to: str


class Admin(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    username: str
    email: str
    department_id: int | None = None
    scope_id: int | None = None
    department: DepartmentNested | None = None
    scope: ScopeNested | None = None
    roles: list[RoleNested] = []
    is_headquarter: bool
    is_active: bool
    # Read-only flags: is_system rows are created by the seed only and
    # frozen through the API; protected rows answer to system accounts.
    is_system: bool = False
    is_protected: bool = False


class AddAdmin(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    username: str = Field(min_length=2, max_length=150)
    email: str = Field(max_length=150)
    password: str = Field(min_length=8, max_length=255)
    department_id: int | None = Field(default=None, ge=1)
    scope_id: int | None = Field(default=None, ge=1)
    is_headquarter: bool = False
    is_active: bool = True
    is_protected: bool | None = None
    model_config = ConfigDict(extra="forbid")

    @field_validator("password", mode="before")
    @classmethod
    def check_password(cls, value: str, info: ValidationInfo) -> str:
        return _validate_password(value)

    @field_validator("name", "username", "email", mode="before")
    @classmethod
    def clean_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            cleaned = value.strip()
            if info.field_name == "username":
                cleaned = cleaned.lower()
                if not re.match(USERNAME_PATTERN, cleaned):
                    raise ValueError("Username does not match required conditions.")
            if info.field_name == "email":
                cleaned = cleaned.lower()
                if not re.match(EMAIL_PATTERN, cleaned):
                    raise ValueError("Email does not match required conditions.")
            return html.escape(cleaned)
        return value


class EditAdmin(BaseModel):
    id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=150)
    email: str = Field(max_length=150)
    department_id: int | None = Field(default=None, ge=1)
    scope_id: int | None = Field(default=None, ge=1)
    is_headquarter: bool = False
    is_active: bool = True
    # Raising the protection (false -> true) is allowed for any caller
    # with this route's permission; lowering it again needs a system
    # account, and ensure_mutable rejects that before this value is used.
    is_protected: bool | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("name", "email", mode="before")
    @classmethod
    def clean_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            cleaned = value.strip()
            if info.field_name == "email":
                cleaned = cleaned.lower()
                if not re.match(EMAIL_PATTERN, cleaned):
                    raise ValueError("Email does not match required conditions.")
            return html.escape(cleaned)
        return value


class EditAdminPassword(BaseModel):
    """Reset another admin's password, or change your own.

    ``old_password`` is required only when the caller changes their own
    password; a caller with ``admin_account_password_update`` may reset
    another admin's password without knowing it.
    """

    id: int = Field(gt=0)
    old_password: str | None = Field(default=None, min_length=8, max_length=255)
    new_password: str = Field(min_length=8, max_length=255)
    confirm_password: str = Field(min_length=8, max_length=255)

    @field_validator("old_password", "new_password", "confirm_password", mode="before")
    @classmethod
    def check_passwords(cls, value: str | None, info: ValidationInfo) -> str | None:
        if value is None:
            return None
        return _validate_password(value)

    @model_validator(mode="after")
    def passwords_match(self) -> "EditAdminPassword":
        if self.new_password != self.confirm_password:
            raise ValueError("New password and confirmation password do not match.")
        return self


class PaginationAdmin(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[Admin] = []


class ResponseAdmin(BaseModel):
    status: int
    message: str
    data: Admin | list[Admin] | PaginationAdmin | int | None = None


def _admin_query():
    return select(table_admin).options(
        joinedload(table_admin.department),
        joinedload(table_admin.scope),
        selectinload(table_admin.roles),
    )


@router.get("/", response_model=ResponseAdmin)
async def get_all(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="limit data"),
    ] = 10,
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="admin_account_view")),
    ] = None,
) -> ResponseAdmin:
    limit = int(limit)

    # --- Redis cache lookup (list of admins) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseAdmin.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    offset = (page - 1) * limit

    total_count = await db.scalar(select(func.count()).select_from(table_admin))
    total_pages = math.ceil(total_count / limit) if total_count else 0

    result = await db.execute(
        _admin_query().order_by(table_admin.id).limit(limit).offset(offset)
    )
    data = result.unique().scalars().all()

    response = ResponseAdmin(
        status=200,
        message="success",
        data=PaginationAdmin(
            total_count=total_count,
            page=page,
            limit=limit,
            total_pages=total_pages,
            items=data,
        ),
    )

    # --- Store in Redis ---
    try:
        cache = await get_cache()
        await cache.set(
            cache_key,
            json.dumps(response.model_dump(mode="json")),
        )
    except Exception:
        pass
    # --- End store ---
    return response


@router.get("/{id}", response_model=ResponseAdmin)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="admin_account_view")),
    ] = None,
) -> ResponseAdmin:
    # --- Redis cache lookup (single admin) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseAdmin.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    result = await db.execute(_admin_query().where(table_admin.id == id))
    data = result.unique().scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Admin with ID '{id}' not found in the system.",
        )
    response = ResponseAdmin(status=200, message="success", data=data)

    # --- Store in Redis ---
    try:
        cache = await get_cache()
        await cache.set(
            cache_key,
            json.dumps(response.model_dump(mode="json")),
        )
    except Exception:
        pass
    # --- End store ---
    return response


@router.post("/", response_model=ResponseAdmin)
async def add(
    item: AddAdmin,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="admin_account_create")),
    ] = None,
) -> ResponseAdmin:
    existing = await db.scalar(
        select(table_admin.id).where(
            or_(
                table_admin.username == item.username,
                table_admin.email == item.email,
            )
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An admin with this username or email already exists.",
        )

    try:
        new_admin = table_admin(
            name=item.name,
            username=item.username,
            email=item.email,
            password=get_password_hash(item.password),
            department_id=item.department_id,
            scope_id=item.scope_id,
            is_headquarter=item.is_headquarter,
            is_active=item.is_active,
            is_protected=item.is_protected,
        )
        db.add(new_admin)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=current_admin.id,
            action=AuditAction.ADMIN_CREATED.value,
            target_resource="admins",
            target_id=new_admin.id,
            changes={
                "new": {
                    "name": new_admin.name,
                    "username": new_admin.username,
                    "email": new_admin.email,
                    "department_id": new_admin.department_id,
                    "scope_id": new_admin.scope_id,
                    "is_headquarter": new_admin.is_headquarter,
                    "is_active": new_admin.is_active,
                    "is_protected": item.is_protected,
                }
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the admins cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:"
            )
        except Exception:
            pass
        # --- End invalidate ---

    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An admin with this username or email already exists.",
        ) from exc
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from exc

    result = await db.execute(_admin_query().where(table_admin.id == new_admin.id))
    saved = result.unique().scalar_one()

    return ResponseAdmin(
        status=200,
        message="Item added successfully.",
        data=saved,
    )


@router.patch("/", response_model=ResponseAdmin)
async def edit(
    item: EditAdmin,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="admin_account_update")),
    ] = None,
) -> ResponseAdmin:
    result = await db.execute(_admin_query().where(table_admin.id == item.id))
    existing_data = result.unique().scalar_one_or_none()
    if not existing_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Admin with ID '{item.id}' not found in the system.",
        )

    # System rows are frozen: a system account may only update its own
    # name and email, and no one may touch another system account.
    ensure_mutable(existing_data, current_admin, action="update", incoming=item)

    if item.id == current_admin.id and not item.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account.",
        )

    if existing_data.email != item.email:
        duplicate = await db.scalar(
            select(table_admin.id).where(
                table_admin.email == item.email,
                table_admin.id != item.id,
            )
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email '{item.email}' is already registered.",
            )

    old_values = {
        "name": existing_data.name,
        "email": existing_data.email,
        "department_id": existing_data.department_id,
        "scope_id": existing_data.scope_id,
        "is_headquarter": existing_data.is_headquarter,
        "is_active": existing_data.is_active,
    }
    existing_data.name = item.name
    existing_data.email = item.email
    existing_data.department_id = item.department_id
    existing_data.scope_id = item.scope_id
    existing_data.is_headquarter = item.is_headquarter
    existing_data.is_active = item.is_active
    apply_protection_flag(existing_data, item)
    new_values = {
        "name": existing_data.name,
        "email": existing_data.email,
        "department_id": existing_data.department_id,
        "scope_id": existing_data.scope_id,
        "is_headquarter": existing_data.is_headquarter,
        "is_active": existing_data.is_active,
    }

    try:
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=current_admin.id,
            action=AuditAction.ADMIN_UPDATED.value,
            target_resource="admins",
            target_id=existing_data.id,
            changes={"old": old_values, "new": new_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the admins cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:"
            )
        except Exception:
            pass
        # --- End invalidate ---

    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered.",
        ) from exc
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from exc

    refreshed = await db.execute(_admin_query().where(table_admin.id == item.id))
    updated = refreshed.unique().scalar_one()

    return ResponseAdmin(
        status=200,
        message="Item updated successfully.",
        data=updated,
    )


@router.patch("/password", response_model=ResponseAdmin)
async def edit_password(
    item: EditAdminPassword,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="admin_account_password_update")),
    ] = None,
) -> ResponseAdmin:
    result = await db.execute(_admin_query().where(table_admin.id == item.id))
    target = result.unique().scalar_one_or_none()
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Admin with ID '{item.id}' not found in the system.",
        )

    # A system account may change only its own password (with the old
    # one verified below); a protected account answers to system
    # accounts only.
    ensure_mutable(target, current_admin, action="update")

    if item.id == current_admin.id:
        if not item.old_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="old_password is required to change your own password.",
            )
        if not verify_password(item.old_password, target.password):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Incorrect old password.",
            )

    target.password = get_password_hash(item.new_password)

    try:
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=current_admin.id,
            action=AuditAction.ADMIN_PASSWORD_UPDATED.value,
            target_resource="admins",
            target_id=target.id,
            changes={"new": {"action": "password_reset"}},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from exc

    # --- Invalidate the admins cache (list + details) + dashboard ---
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:")
    except Exception:
        pass
    # --- End invalidate ---

    return ResponseAdmin(
        status=200,
        message="Password updated successfully.",
        data=target.id,
    )


@router.delete("/{id}", response_model=ResponseAdmin)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="admin_account_delete")),
    ] = None,
) -> ResponseAdmin:
    if id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own account.",
        )

    target = await db.get(table_admin, id)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Admin with ID '{id}' not found in the system.",
        )

    # System rows can never be deleted - by anyone, including the system
    # account itself. Protected rows answer to system accounts only.
    ensure_mutable(target, current_admin, action="delete")

    old_values = {
        "name": target.name,
        "username": target.username,
        "email": target.email,
        "department_id": target.department_id,
        "scope_id": target.scope_id,
        "is_headquarter": target.is_headquarter,
        "is_active": target.is_active,
    }

    try:
        await db.delete(target)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=current_admin.id,
            action=AuditAction.ADMIN_DELETED.value,
            target_resource="admins",
            target_id=target.id,
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "This admin is still referenced by other records and cannot be deleted."
            ),
        ) from exc
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred during deletion process.",
        ) from exc

    # --- Invalidate the admins cache (list + details) + dashboard ---
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:")
    except Exception:
        pass
    # --- End invalidate ---

    return ResponseAdmin(
        status=200,
        message="Deleted successfully.",
        data=id,
    )
