"""Assign shared roles to dashboard accounts.

The role catalog is shared with the user panel, but a role only applies to
the side recorded in ``roles.applies_to``. This module refuses to assign an
admin-only role to a user (that is done by ``user_roles.py``) and refuses to
assign a user-only role to an admin.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import and_, delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.enums import RoleAppliesTo
from db.postgres import get_db
from models.reference import (
    Admin as table_admin,
    Role as table_role,
    admin_roles,
)
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import ensure_mutable
from core.cache import get_cache


router = APIRouter()

ADMIN_ROLE_SCOPES = {RoleAppliesTo.ADMIN.value, RoleAppliesTo.BOTH.value}

# The cached admin list/detail responses embed the assigned roles, so a
# role link change invalidates the admins family and the dashboard.
CACHE_ADMINS_LIST_PREFIX = "list:admin:admins"
CACHE_ADMINS_ITEM_PREFIX = "item:admin:admins"


async def _invalidate_admin_caches() -> None:
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            CACHE_ADMINS_LIST_PREFIX, CACHE_ADMINS_ITEM_PREFIX, "dash:"
        )
    except Exception:
        pass  # graceful degradation


class AdminRole(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    admin_id: int = Field(gt=0, examples=[1])
    role_id: int = Field(gt=0, examples=[1])


class AssignAdminRoleSchema(BaseModel):
    admin_id: int = Field(gt=0, examples=[1])
    role_id: int = Field(gt=0, examples=[1])


class ResponseAdminRole(BaseModel):
    status: int
    message: str
    data: AdminRole | None = None


async def _get_admin(db: AsyncSession, admin_id: int):
    admin = await db.get(table_admin, admin_id)
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Admin with ID '{admin_id}' not found in the system.",
        )
    return admin


async def _get_role(db: AsyncSession, role_id: int):
    role = await db.get(table_role, role_id)
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{role_id}' not found in the system.",
        )
    return role


@router.post("/assign", response_model=ResponseAdminRole)
async def assign(
    item: AssignAdminRoleSchema,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_admin: Annotated[
        table_admin,
        Depends(require_permission(permission_code="admin_role_assign")),
    ] = None,
) -> ResponseAdminRole:
    admin = await _get_admin(db, item.admin_id)
    role = await _get_role(db, item.role_id)

    # System rows are frozen (a system role can never be granted), and
    # protected rows answer to the system account only.
    ensure_mutable(admin, current_admin, action="link")
    ensure_mutable(role, current_admin, action="link")

    if role.applies_to not in ADMIN_ROLE_SCOPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This role cannot be assigned to an admin.",
        )

    existing = await db.scalar(
        select(admin_roles).where(
            and_(
                admin_roles.c.admin_id == admin.id,
                admin_roles.c.role_id == role.id,
            )
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This role is already assigned to the admin.",
        )

    try:
        await db.execute(
            insert(admin_roles).values(
                admin_id=admin.id,
                role_id=role.id,
            )
        )
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=current_admin.id,
            action=AuditAction.ADMIN_ROLE_ASSIGNED.value,
            target_resource="admin_roles",
            target_id=admin.id,
            changes={"new": {
                "role_id": role.id,
                "role_key": role.role_key,
                "admin_id": admin.id,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred during linking process.",
        ) from exc

    await _invalidate_admin_caches()

    return ResponseAdminRole(
        status=200,
        message="Role assigned to admin successfully.",
        data=AdminRole(admin_id=admin.id, role_id=role.id),
    )


@router.delete(
    "/role/{role_id}/admin/{admin_id}",
    response_model=ResponseAdminRole,
)
async def unassign(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    role_id: Annotated[int, Path(gt=0)],
    admin_id: Annotated[int, Path(gt=0)],
    current_admin: Annotated[
        table_admin,
        Depends(require_permission(permission_code="admin_role_delete")),
    ] = None,
) -> ResponseAdminRole:
    admin = await _get_admin(db, admin_id)
    role = await _get_role(db, role_id)

    # Revoking a system role is forbidden for everybody; protected rows
    # answer to the system account only.
    ensure_mutable(admin, current_admin, action="unlink")
    ensure_mutable(role, current_admin, action="unlink")

    try:
        result = await db.execute(
            delete(admin_roles).where(
                and_(
                    admin_roles.c.admin_id == admin.id,
                    admin_roles.c.role_id == role.id,
                )
            )
        )
        deleted = result.rowcount
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=current_admin.id,
            action=AuditAction.ADMIN_ROLE_UNASSIGNED.value,
            target_resource="admin_roles",
            target_id=admin.id,
            changes={"old": {
                "role_id": role.id,
                "role_key": role.role_key,
                "admin_id": admin.id,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred during unlinking process.",
        ) from exc

    await _invalidate_admin_caches()

    if deleted == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This role is not assigned to this admin.",
        )

    return ResponseAdminRole(
        status=200,
        message="Role removed from admin successfully.",
        data=AdminRole(admin_id=admin.id, role_id=role.id),
    )
