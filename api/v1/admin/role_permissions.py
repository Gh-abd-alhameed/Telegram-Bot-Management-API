from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from pydantic import BaseModel, field_validator, ValidationInfo, Field, ConfigDict
import html
from sqlalchemy import select, func, and_, insert, delete
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import (
    Role as table_role,
    Permission as table_permission,
    role_permissions,
    Admin as SQLAlchemyAdmin,
)
from db.postgres import get_db
from typing import Annotated
import math
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import ensure_mutable
from app_logging import logger
from core.cache import get_cache


router = APIRouter()

# The cached role responses embed the assigned permissions (the
# "role permissions" detail route), so a permission link change invalidates
# the roles family and the dashboard aggregates.
CACHE_ROLES_LIST_PREFIX = "list:admin:roles"
CACHE_ROLES_ITEM_PREFIX = "item:admin:roles"


async def _invalidate_role_caches() -> None:
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            CACHE_ROLES_LIST_PREFIX,
            CACHE_ROLES_ITEM_PREFIX,
            "list:user:roles",
            "item:user:roles",
            "dash:",
        )
    except Exception:
        pass  # graceful degradation


class RolePermissions(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    role_id: int = Field(gt=0, examples=[1])
    permission_id: int = Field(gt=0, examples=[1])


class AssignPermissionSchema(BaseModel):
    role_id: int = Field(gt=0, examples=[1])
    permission_id: int = Field(gt=0, examples=[1])


class ResponseRolePermission(BaseModel):
    status: int
    message: str
    data: RolePermissions | None = None


@router.delete("/role/{role_id}/perm/{perm_id}", response_model=ResponseRolePermission)
async def delete_permission_to_role(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    role_id: Annotated[int, Path(gt=0)],
    perm_id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="role_permission_delete")),
    ] = None,
) -> ResponseRolePermission:
    role_query = select(table_role).where(table_role.id == role_id)
    role_result = await db.execute(role_query)
    role = role_result.scalar_one_or_none()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{role_id}' not found in the system.",
        )
    perm_query = select(table_permission).where(table_permission.id == perm_id)
    perm_result = await db.execute(perm_query)
    permission = perm_result.scalar_one_or_none()
    if not permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Permission with ID '{perm_id}' not found in the system.",
        )

    # Permissions themselves carry no flags, but the role does: system
    # roles are frozen and protected roles answer to the system account.
    ensure_mutable(role, user, action="unlink")

    try:
        rem = delete(role_permissions).where(
            and_(
                role_permissions.c.role_id == role.id,
                role_permissions.c.permission_id == permission.id,
            )
        )
        result = await db.execute(rem)
        deleted = result.rowcount
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.ROLE_PERMISSION_UNASSIGNED.value,
            target_resource="role_permissions",
            target_id=role.id,
            changes={"old": {
                "permission_id": permission.id,
                "permission_code": permission.backend_code,
                "role_id": role.id,
                "role_key": role.role_key,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred during linking process.",
        ) from e

    await _invalidate_role_caches()

    if deleted == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This permission is not linked to this role.",
        )
    return ResponseRolePermission(
        status=200,
        message="Deleted successfully.",
        data=RolePermissions(permission_id=permission.id, role_id=role.id),
    )


@router.post("/assign", response_model=ResponseRolePermission)
async def assign_permission_to_role(
    item: AssignPermissionSchema, 
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="role_permission_assign")),
    ] = None,
) -> ResponseRolePermission:
    role_query = select(table_role).where(table_role.id == item.role_id)
    role_result = await db.execute(role_query)
    role = role_result.scalar_one_or_none()

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{item.role_id}' not found in the system.",
        )
    perm_query = select(table_permission).where(
        table_permission.id == item.permission_id
    )
    perm_result = await db.execute(perm_query)
    permission = perm_result.scalar_one_or_none()

    if not permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Permission with ID '{item.permission_id}' not found in the system.",
        )

    # System roles are frozen: their permission links cannot be changed.
    ensure_mutable(role, user, action="link")

    role_perm_query = select(role_permissions).where(
        and_(
            role_permissions.c.role_id == role.id,
            role_permissions.c.permission_id == permission.id,
        )
    )
    role_perm_result = await db.execute(role_perm_query)
    role_perm = role_perm_result.scalar_one_or_none()
    if role_perm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This permission is already linked to this role.",
        )
    try:
        new_data = insert(role_permissions).values(
            role_id=role.id, permission_id=permission.id
        )
        await db.execute(new_data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.ROLE_PERMISSION_ASSIGNED.value,
            target_resource="role_permissions",
            target_id=role.id,
            changes={"new": {
                "permission_id": permission.id,
                "permission_code": permission.backend_code,
                "role_id": role.id,
                "role_key": role.role_key,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        logger.exception(
            f"Failed to assign permission to role: role_id={role.id}, "
            f"permission_id={permission.id}"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred during linking process.",
        ) from e

    await _invalidate_role_caches()

    return ResponseRolePermission(
        status=200,
        message="Permission linked to role successfully.",
        data=RolePermissions(permission_id=permission.id, role_id=role.id),
    )
