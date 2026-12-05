from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from pydantic import BaseModel, field_validator, ValidationInfo, Field, ConfigDict
import html
import json
from sqlalchemy import select, func,or_
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import Role as table_role, Admin as SQLAlchemyAdmin
from db.postgres import get_db
from typing import Annotated, Literal
import math
from sqlalchemy.orm import selectinload
from core.enums import RoleAppliesTo
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import ensure_mutable
from core.cache import get_cache


router = APIRouter()

# Cache key families for this resource: the paginated list, the single item,
# the key lookup and the per-role permissions share one invalidation root.
CACHE_LIST_PREFIX = "list:admin:roles"
CACHE_ITEM_PREFIX = "item:admin:roles"


class PermissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    backend_code: str
    display_name: str
    group_name: str


class Role(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role_name: str = Field(min_length=2, max_length=150, examples=["hr"])
    role_key: str = Field(
        min_length=3,
        max_length=50,
        pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$",
        examples=["Hr_D"],
    )
    applies_to: RoleAppliesTo
    # Read-only flags: system roles are frozen, protected roles answer to
    # the system account only.
    is_system: bool = False
    is_protected: bool = False


class RoleWithPermissions(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role_name: str = Field(min_length=2, max_length=150, examples=["hr"])
    role_key: str = Field(
        min_length=3,
        max_length=50,
        pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$",
        examples=["Hr_D"],
    )
    applies_to: RoleAppliesTo
    is_system: bool = False
    is_protected: bool = False
    permissions: list[PermissionResponse] = []

    @field_validator("permissions", mode="before")
    @classmethod
    def ensure_permissions_is_list(cls, v):
        if v is None:
            return []
        return v


class AddRole(BaseModel):
    role_name: str = Field(min_length=2, max_length=150, examples=["hr"])
    role_key: str = Field(
        min_length=3,
        max_length=50,
        pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$",
        examples=["Hr_D"],
    )
    applies_to: RoleAppliesTo = RoleAppliesTo.BOTH
    # is_system is deliberately absent: system roles are created by the
    # seed only, and extra="forbid" rejects any attempt to send it.
    is_protected: bool = False

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            # Convert special characters like < > & " ' to safe HTML Entities
            return html.escape(value.strip())
        return value


class PaginationRole(BaseModel):
    total_count: int = 0
    page: int = 0
    limit: int = 0
    total_pages: int = 0
    items: list[Role] = []


class ResponseRole(BaseModel):
    status: int = 000
    message: str = ""
    data: (
        Role
        | list[Role]
        | RoleWithPermissions
        | list[RoleWithPermissions]
        | PaginationRole
        | int
        | None
    ) = None


@router.get("/", response_model=ResponseRole)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="Number of items per page"),
    ] = 10,
    applies_to: Annotated[
        RoleAppliesTo,
        Query(
            description="Filter roles by target entity type: 'admin', 'user', or 'both' (applies to all)."
        ),
    ] = None,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="role_view")),
    ] = None,
) -> ResponseRole:
    target_applies_to = (
        applies_to
        if isinstance(applies_to, RoleAppliesTo)
        else RoleAppliesTo.BOTH.value
    )
    print(applies_to)
    limit = int(limit)
    offset = (page - 1) * limit

    # --- Redis cache lookup (paginated roles) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}:{target_applies_to}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseRole.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---
    conditions = []
    if target_applies_to != RoleAppliesTo.BOTH.value:
        conditions.append(
            or_(
                table_role.applies_to == target_applies_to,
                table_role.applies_to == RoleAppliesTo.BOTH.value,
            )
        )
    count_query = select(func.count()).select_from(table_role)
    if conditions:
        count_query = count_query.where(*conditions)

    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one()

    total_pages = math.ceil(total_count / limit)
    data_query = select(table_role)
    if conditions:
        data_query = select(table_role).where(*conditions)
    data_query = data_query.limit(limit).offset(offset)

    data_result = await db.execute(data_query)
    data = data_result.scalars().all()
    response = ResponseRole(
        status=200,
        message="success",
        data=PaginationRole(
            limit=limit,
            items=data,
            total_count=total_count,
            total_pages=total_pages,
            page=page,
        ),
    )

    # --- Store in Redis ---
    try:
        cache = await get_cache()
        await cache.set(cache_key, json.dumps(response.model_dump(mode="json")))
    except Exception:
        pass
    # --- End store ---
    return response


@router.get("/{id}", response_model=ResponseRole)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="role_view")),
    ] = None,
) -> ResponseRole:
    # --- Redis cache lookup (single role) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseRole.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = select(table_role).where(table_role.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    response = ResponseRole(status=200, message="success", data=data)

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


@router.get("/key/{key}", response_model=ResponseRole)
async def get_by_key(
    db: Annotated[AsyncSession, Depends(get_db)],
    key: Annotated[
        str, Path(min_length=3, max_length=50, pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$")
    ],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="role_view")),
    ] = None,
) -> ResponseRole:
    # --- Redis cache lookup (role by key, normalized) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:key:{key.strip().lower()}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseRole.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = select(table_role).where(table_role.role_key == key)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item  '{key}' not found in the system.",
        )
    response = ResponseRole(status=200, message="success", data=data)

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


@router.get("/{id}/permissions", response_model=ResponseRole)
async def get_permissions(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: int,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="role_view")),
    ] = None,
) -> ResponseRole:
    # --- Redis cache lookup (role permissions) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:perms:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseRole.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = (
        select(table_role)
        .options(selectinload(table_role.permissions))
        .where(table_role.id == id)
    )
    result = await db.execute(query)
    permissions = result.scalar_one_or_none()

    if not permissions:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{id}' not found.",
        )
    response = ResponseRole(status=200, message="success", data=permissions)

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


@router.post("/", response_model=ResponseRole)
async def add(
    item: AddRole,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="role_create")),
    ] = None,
) -> ResponseRole:

    query = select(table_role).where(table_role.role_key == item.role_key)
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if existing_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Code '{item.role_key}' already registered in the system.",
        )
    try:
        new_data = table_role(
            role_name=item.role_name,
            role_key=item.role_key,
            applies_to=item.applies_to.value,
            is_protected=item.is_protected,
        )
        db.add(new_data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.ROLE_CREATED.value,
            target_resource="roles",
            target_id=new_data.id,
            changes={
                "new": {
                    "role_name": new_data.role_name,
                    "role_key": new_data.role_key,
                    "applies_to": new_data.applies_to,
                }
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        await db.refresh(new_data)
        # --- Invalidate the roles cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                "list:user:roles",
                "item:user:roles",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e
    return ResponseRole(
        data=new_data,
        status=200,
        message="Item added successfully.",
    )


@router.delete("/{id}", response_model=ResponseRole)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="role_delete")),
    ] = None,
) -> ResponseRole:
    query = select(table_role).where(table_role.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Permission with ID '{id}' not found in the system.",
        )
    # System roles can never be deleted; protected roles answer to the
    # system account only.
    ensure_mutable(data, user, action="delete")
    old_values = {
        "role_name": data.role_name,
        "role_key": data.role_key,
        "applies_to": data.applies_to,
    }
    try:
        await db.delete(data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.ROLE_DELETED.value,
            target_resource="roles",
            target_id=data.id,
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the roles cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                "list:user:roles",
                "item:user:roles",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---

    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred during deletion process.",
        ) from e
    return ResponseRole(
        status=200,
        message=f"Permission with ID '{id}' deleted successfully.",
        data=data.id,  # Or you can return 'permission' if you want to return the deleted item
    )
