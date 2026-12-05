from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from pydantic import BaseModel, field_validator, ValidationInfo, Field, ConfigDict
import html
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import ApiKeyRole as table_api_key_role, Admin as SQLAlchemyAdmin
from db.postgres import get_db
from typing import Annotated, Literal
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import apply_protection_flag, ensure_mutable
import math
from sqlalchemy.orm import selectinload
from core.cache import get_cache
import json

router = APIRouter()

# Cache key families for this resource. API-key role rows are embedded in
# the cached api-keys responses too, so writes invalidate both families.
CACHE_LIST_PREFIX = "list:admin:api-key-roles"
CACHE_ITEM_PREFIX = "item:admin:api-key-roles"
CACHE_API_KEYS_LIST_PREFIX = "list:admin:api-keys"
CACHE_API_KEYS_ITEM_PREFIX = "item:admin:api-keys"


class PermissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    backend_code: str
    display_name: str
    group_name: str


class ApiKeyRole(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role_name: str
    role_key: str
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
    is_system: bool = False
    is_protected: bool = False
    permissions: list[PermissionResponse] = []

    @field_validator("permissions", mode="before")
    @classmethod
    def ensure_permissions_is_list(cls, v):
        if v is None:
            return []
        return v


class AddApiKeyRole(BaseModel):
    role_name: str = Field(min_length=2, max_length=150, examples=["api_admin"])
    role_key: str = Field(
        min_length=3,
        max_length=50,
        pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$",
        examples=["api_admin"],
    )
    # is_system is deliberately absent: system roles come from the seed only.
    is_protected: bool = False

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            return html.escape(value.strip())
        return value


class EditApiKeyRole(BaseModel):
    id: int = Field(gt=0, examples=[1])
    role_name: str = Field(min_length=2, max_length=150, examples=["api_admin"])
    role_key: str = Field(
        min_length=3,
        max_length=50,
        pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$",
        examples=["api_admin"],
    )
    is_protected: bool | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            return html.escape(value.strip())
        return value


class PaginationApiKeyRole(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[ApiKeyRole] = []


class ResponseApiKeyRole(BaseModel):
    status: int
    message: str
    data: (
        ApiKeyRole
        | list[ApiKeyRole]
        | PaginationApiKeyRole
        | RoleWithPermissions
        | int
        | None
    ) = None


@router.get("/", response_model=ResponseApiKeyRole)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="limit data"),
    ] = 10,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_role_view")),
    ] = None,
) -> ResponseApiKeyRole:
    limit = int(limit)
    # --- Redis cache lookup (paginated API key roles) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseApiKeyRole.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---
    offset = (page - 1) * limit
    count_query = select(func.count()).select_from(table_api_key_role)
    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one()
    total_pages = math.ceil(total_count / limit)
    data_query = select(table_api_key_role).limit(limit).offset(offset)
    data_result = await db.execute(data_query)
    data = data_result.unique().scalars().all()
    response = ResponseApiKeyRole(
        status=200,
        message="success",
        data=PaginationApiKeyRole(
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
        await cache.set(
            cache_key,
            json.dumps(response.model_dump(mode="json")),
        )
    except Exception:
        pass
    # --- End store ---
    return response

@router.get("/{id}", response_model=ResponseApiKeyRole)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_role_view")),
    ] = None,
) -> ResponseApiKeyRole:
    # --- Redis cache lookup (single API key role) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseApiKeyRole.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---
    query = (
        select(table_api_key_role)
        .options(selectinload(table_api_key_role.permissions))
        .where(table_api_key_role.id == id)
    )
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role '{id}' not found.",
        )
    response = ResponseApiKeyRole(status=200, message="success", data=data)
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

@router.post("/", response_model=ResponseApiKeyRole)
async def add(
    item: AddApiKeyRole,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_role_create")),
    ] = None,
) -> ResponseApiKeyRole:
    query = select(table_api_key_role).where(
        table_api_key_role.role_key == item.role_key
    )
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if existing_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Code '{item.role_key}' already registered.",
        )
    try:
        new_data = table_api_key_role(
            role_name=item.role_name,
            role_key=item.role_key,
            is_protected=item.is_protected,
        )
        db.add(new_data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.API_KEY_ROLE_CREATED.value,
            target_resource="api_key_roles",
            target_id=new_data.id,
            changes={
                "new": {"role_name": new_data.role_name, "role_key": new_data.role_key}
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
        await db.refresh(new_data)
        # --- Invalidate the API key roles cache (list + details),
        #     the api-keys responses that embed roles, and the dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                CACHE_API_KEYS_LIST_PREFIX,
                CACHE_API_KEYS_ITEM_PREFIX,
                "list:user:api-key-roles",
                "item:user:api-key-roles",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving role.",
        ) from e
    return ResponseApiKeyRole(
        data=new_data,
        status=200,
        message="Role added successfully.",
    )

@router.put("/", response_model=ResponseApiKeyRole)
async def edit(
    item: EditApiKeyRole,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_role_update")),
    ] = None,
) -> ResponseApiKeyRole:
    query = select(table_api_key_role).where(table_api_key_role.id == item.id)
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if not existing_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role '{item.id}' not found.",
        )
    # System roles are frozen; protected roles answer to the system account.
    ensure_mutable(existing_data, user, action="update", incoming=item)

    if existing_data.role_key != item.role_key:
        check_query = select(table_api_key_role).where(
            table_api_key_role.role_key == item.role_key
        )
        check_result = await db.execute(check_query)
        if check_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Code '{item.role_key}' already registered.",
            )

    old_values = {
        "role_name": existing_data.role_name,
        "role_key": existing_data.role_key,
    }
    existing_data.role_name = item.role_name
    existing_data.role_key = item.role_key
    apply_protection_flag(existing_data, item)
    new_values = {
        "role_name": existing_data.role_name,
        "role_key": existing_data.role_key,
    }
    try:
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.API_KEY_ROLE_UPDATED.value,
            target_resource="api_key_roles",
            target_id=existing_data.id,
            changes={"old": old_values, "new": new_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        await db.refresh(existing_data)

        # --- Invalidate the API key roles cache (list + details),
        #     the api-keys responses that embed roles, and the dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                CACHE_API_KEYS_LIST_PREFIX,
                CACHE_API_KEYS_ITEM_PREFIX,
                "list:user:api-key-roles",
                "item:user:api-key-roles",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while modifying role.",
        ) from e
    return ResponseApiKeyRole(
        data=existing_data,
        status=200,
        message="Role modified successfully.",
    )


@router.delete("/{id}", response_model=ResponseApiKeyRole)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_role_delete")),
    ] = None,
) -> ResponseApiKeyRole:
    query = select(table_api_key_role).where(table_api_key_role.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role '{id}' not found.",
        )
    # System roles can never be deleted; protected roles answer to the
    # system account only.
    ensure_mutable(data, user, action="delete")
    old_values = {
        "role_name": data.role_name,
        "role_key": data.role_key,
    }
    try:
        await db.delete(data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.API_KEY_ROLE_DELETED.value,
            target_resource="api_key_roles",
            target_id=data.id,
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the API key roles cache (list + details),
        #     the api-keys responses that embed roles, and the dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                CACHE_API_KEYS_LIST_PREFIX,
                CACHE_API_KEYS_ITEM_PREFIX,
                "list:user:api-key-roles",
                "item:user:api-key-roles",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---

    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while deleting role.",
        ) from e
    return ResponseApiKeyRole(
        status=200,
        message=f"Role '{id}' deleted successfully.",
        data=data.id,
    )