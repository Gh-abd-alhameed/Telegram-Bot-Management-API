from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, and_, insert, delete
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import (
    ApiKeyRole as table_api_key_role,
    Permission as table_permission,
    api_key_role_permissions,
    Admin as SQLAlchemyAdmin,
)
from db.postgres import get_db
from typing import Annotated
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import ensure_mutable
from core.cache import get_cache


router = APIRouter()

# This router has no cacheable GET of its own, but its link changes touch
# the API-key-role rows embedded in cached responses and the dashboard,
# so both families are invalidated conservatively (approved rule: every
# write invalidates its resource family plus "dash:").
CACHE_API_KEY_ROLES_LIST_PREFIX = "list:admin:api-key-roles"
CACHE_API_KEY_ROLES_ITEM_PREFIX = "item:admin:api-key-roles"


async def _invalidate_api_key_role_caches() -> None:
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            CACHE_API_KEY_ROLES_LIST_PREFIX,
            CACHE_API_KEY_ROLES_ITEM_PREFIX,
            "dash:",
        )
    except Exception:
        pass  # graceful degradation

class ApiKeyRolePermissions(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    api_key_role_id: int = Field(gt=0, examples=[1])
    permission_id: int = Field(gt=0, examples=[1])

class AssignApiKeyPermissionSchema(BaseModel):
    api_key_role_id: int = Field(gt=0, examples=[1])
    permission_id: int = Field(gt=0, examples=[1])

class ResponseApiKeyRolePermission(BaseModel):
    status: int
    message: str
    data: ApiKeyRolePermissions | None = None

@router.delete("/role/{role_id}/perm/{perm_id}", response_model=ResponseApiKeyRolePermission)
async def delete_permission_to_api_key_role(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    role_id: Annotated[int, Path(gt=0)],
    perm_id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_role_permission_delete")),
    ] = None,
) -> ResponseApiKeyRolePermission:
    role_query = select(table_api_key_role).where(table_api_key_role.id == role_id)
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

    # Permissions carry no flags, but the API key role does: system roles
    # are frozen and protected roles answer to the system account only.
    ensure_mutable(role, user, action="unlink")

    try:
        rem = delete(api_key_role_permissions).where(
            and_(
                api_key_role_permissions.c.api_key_role_id == role.id,
                api_key_role_permissions.c.permission_id == permission.id,
            )
        )
        result = await db.execute(rem)
        deleted = result.rowcount
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.API_KEY_ROLE_PERMISSION_UNASSIGNED.value,
            target_resource="api_key_role_permissions",
            target_id=role.id,
            changes={"old": {
                "permission_id": permission.id,
                "permission_code": permission.backend_code,
                "api_key_role_id": role.id,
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
            detail="Error occurred during deletion process.",
        ) from e

    await _invalidate_api_key_role_caches()

    if deleted == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This permission is not linked to this API key role.",
        )
        
    return ResponseApiKeyRolePermission(
        status=200,
        message="Deleted successfully.",
        data=ApiKeyRolePermissions(permission_id=permission.id, api_key_role_id=role.id),
    )

@router.post("/assign", response_model=ResponseApiKeyRolePermission)
async def assign_permission_to_api_key_role(
    item: AssignApiKeyPermissionSchema, 
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_role_permission_assign")),
    ] = None,
) -> ResponseApiKeyRolePermission:
    role_query = select(table_api_key_role).where(table_api_key_role.id == item.api_key_role_id)
    role_result = await db.execute(role_query)
    role = role_result.scalar_one_or_none()

    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{item.api_key_role_id}' not found in the system.",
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

    # System API key roles are frozen: their permission links cannot change.
    ensure_mutable(role, user, action="link")

    role_perm_query = select(api_key_role_permissions).where(
        and_(
            api_key_role_permissions.c.api_key_role_id == role.id,
            api_key_role_permissions.c.permission_id == permission.id,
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
        new_data = insert(api_key_role_permissions).values(
            api_key_role_id=role.id, permission_id=permission.id
        )
        await db.execute(new_data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.API_KEY_ROLE_PERMISSION_ASSIGNED.value,
            target_resource="api_key_role_permissions",
            target_id=role.id,
            changes={"new": {
                "permission_id": permission.id,
                "permission_code": permission.backend_code,
                "api_key_role_id": role.id,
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

    await _invalidate_api_key_role_caches()

    return ResponseApiKeyRolePermission(
        status=200,
        message="Permission linked to role successfully.",
        data=ApiKeyRolePermissions(permission_id=permission.id, api_key_role_id=role.id),
    )
