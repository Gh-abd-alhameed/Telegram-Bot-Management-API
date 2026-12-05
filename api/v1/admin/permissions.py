"""Read-only view of the permission catalog.

The ``permissions`` table is managed by the startup seed only
(``services.initial_data``, fed from ``core.permissions``). There are no
create or delete endpoints - and no ``permission_create`` /
``permission_delete`` codes - so the catalog cannot drift from the source
code through the API.
"""

import json
import math
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.postgres import get_db
from models.reference import Permission as table_permission, Admin as SQLAlchemyAdmin
from services.authorization import require_permission
from core.cache import get_cache


router = APIRouter()

# Cache key families for this resource. The permissions table is read-only
# (managed by the startup seed only), so there is no invalidation path:
# the catalog cannot drift through the API.
CACHE_LIST_PREFIX = "list:admin:permissions"
CACHE_ITEM_PREFIX = "item:admin:permissions"


class Permission(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    group_name: str = Field(min_length=4, max_length=150, examples=["account"])
    display_name: str = Field(min_length=4, max_length=150, examples=["view"])
    backend_code: str = Field(
        min_length=4,
        max_length=150,
        pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$",
        examples=["view_users"],
    )


class PaginationPermissions(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[Permission] = []


class ResponsePermission(BaseModel):
    status: int
    message: str
    data: Permission | list[Permission] | PaginationPermissions | int | None = None


@router.get("/{id}", response_model=ResponsePermission)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="permission_view")),
    ] = None,
) -> ResponsePermission:
    # --- Redis cache lookup (single permission) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponsePermission.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = select(table_permission).where(table_permission.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    response = ResponsePermission(status=200, message="success", data=data)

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


@router.get("/code/{code}", response_model=ResponsePermission)
async def get_by_code(
    db: Annotated[AsyncSession, Depends(get_db)],
    code: Annotated[
        str, Path(min_length=4, max_length=150, pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$")
    ],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="permission_view")),
    ] = None,
) -> ResponsePermission:
    # --- Redis cache lookup (permission by code, normalized) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:code:{code.strip().lower()}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponsePermission.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = select(table_permission).where(table_permission.backend_code == code)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item  '{code}' not found in the system.",
        )
    response = ResponsePermission(status=200, message="success", data=data)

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


@router.get("/", response_model=ResponsePermission)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(ge=1, description="page number"),
    ] = 1000,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="permission_view")),
    ] = None,
) -> ResponsePermission:
    limit = int(limit)
    offset = (page - 1) * limit

    # --- Redis cache lookup (paginated permissions) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponsePermission.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    count_query = select(func.count()).select_from(table_permission)
    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one()

    total_pages = math.ceil(total_count / limit)
    data_query = select(table_permission).limit(limit).offset(offset)
    data_result = await db.execute(data_query)
    data = data_result.scalars().all()
    response = ResponsePermission(
        status=200,
        message="success",
        data=PaginationPermissions(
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
