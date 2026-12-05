from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from pydantic import BaseModel, field_validator, ValidationInfo, Field, ConfigDict
from sqlalchemy import select, func, and_, insert, delete
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import (
    Role as table_role,
    User as table_user,
    user_roles,
    Admin as SQLAlchemyAdmin,
)
from core.enums import RoleAppliesTo
from db.postgres import get_db
from typing import Annotated
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import ensure_mutable
from core.cache import get_cache


router = APIRouter()

# The cached user list/detail responses embed the assigned roles, and the
# dashboard shows a "users_without_roles" alert, so a role link change
# invalidates the users family and the dashboard aggregates.
CACHE_USERS_LIST_PREFIX = "list:admin:users"
CACHE_USERS_ITEM_PREFIX = "item:admin:users"


async def _invalidate_user_caches() -> None:
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            CACHE_USERS_LIST_PREFIX, CACHE_USERS_ITEM_PREFIX, "dash:"
        )
    except Exception:
        pass  # graceful degradation


class UserRole(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    role_id: int = Field(gt=0, examples=[1])
    user_id: int = Field(gt=0, examples=[1])


class AssignUserRoleSchema(BaseModel):
    role_id: int = Field(gt=0, examples=[1])
    user_id: int = Field(gt=0, examples=[1])


class ResponseUserRole(BaseModel):
    status: int
    message: str
    data: UserRole | None = None


@router.delete("/role/{role_id}/user/{user_id}", response_model=ResponseUserRole)
async def delete_permission_to_role(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    role_id: Annotated[int, Path(gt=0)],
    user_id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="user_role_delete")),
    ] = None,
) -> ResponseUserRole:
    role_query = select(table_role).where(table_role.id == role_id)
    role_result = await db.execute(role_query)
    role = role_result.scalar_one_or_none()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{role_id}' not found in the system.",
        )
    user_query = select(table_user).where(table_user.id == user_id)
    user_result = await db.execute(user_query)
    target_user = user_result.scalar_one_or_none()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID '{user_id}' not found in the system.",
        )

    # System roles cannot be revoked; protected rows answer to the system
    # account only.
    ensure_mutable(target_user, user, action="unlink")
    ensure_mutable(role, user, action="unlink")

    try:
        rem = delete(user_roles).where(
            and_(
                user_roles.c.role_id == role.id,
                user_roles.c.user_id == target_user.id,
            )
        )
        result = await db.execute(rem)
        deleted = result.rowcount
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.USER_ROLE_UNASSIGNED.value,
            target_resource="user_roles",
            target_id=target_user.id,
            changes={"old": {
                "role_id": role.id,
                "role_key": role.role_key,
                "user_id": target_user.id,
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

    await _invalidate_user_caches()

    if deleted == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This role is not linked to this user.",
        )
    return ResponseUserRole(
        status=200,
        message="Deleted successfully.",
        data=UserRole(user_id=target_user.id, role_id=role.id),
    )


@router.post("/assign", response_model=ResponseUserRole)
async def assign(
    item: AssignUserRoleSchema, 
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="user_role_assign")),
    ] = None,
) -> ResponseUserRole:
    role_query = select(table_role).where(table_role.id == item.role_id)
    role_result = await db.execute(role_query)
    role = role_result.scalar_one_or_none()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{item.role_id}' not found in the system.",
        )
    if role.applies_to not in (
        RoleAppliesTo.USER.value,
        RoleAppliesTo.BOTH.value,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This role cannot be assigned to a user.",
        )
    user_query = select(table_user).where(table_user.id == item.user_id)
    user_result = await db.execute(user_query)
    target_user = user_result.scalar_one_or_none()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # System roles cannot be granted; protected rows answer to the system
    # account only.
    ensure_mutable(target_user, user, action="link")
    ensure_mutable(role, user, action="link")

    role_user_query = select(user_roles).where(
        and_(
            user_roles.c.role_id == role.id,
            user_roles.c.user_id == target_user.id,
        )
    )
    role_user_result = await db.execute(role_user_query)
    role_user = role_user_result.scalar_one_or_none()
    if role_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This role is linked to the user",
        )
    try:
        new_data = insert(user_roles).values(
            role_id=role.id, user_id=target_user.id
        )
        await db.execute(new_data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.USER_ROLE_ASSIGNED.value,
            target_resource="user_roles",
            target_id=target_user.id,
            changes={"new": {
                "role_id": role.id,
                "role_key": role.role_key,
                "user_id": target_user.id,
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

    await _invalidate_user_caches()

    return ResponseUserRole(
        status=200,
        message="Role linked to user successfully.",
        data=UserRole(user_id=target_user.id, role_id=role.id),
    )
