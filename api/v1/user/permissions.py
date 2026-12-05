"""The permission catalog as the end user sees it.

The panel is read-only: the catalog is managed from the dashboard. A user
may look at the codes to understand what a role grants, but may not create
or change a permission.
"""

import math
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.v1.schemas.common import (
    PaginationPermissions,
    PermissionInfo,
    ResponsePermission,
)
from db.postgres import get_db
from models.reference import Permission as table_permission
from services.unified_authorization import require_unified_permission
from core.cache import get_cache
import json


router = APIRouter()

# Cache key families for this read-only catalog. The permissions table is
# managed by the startup seed only, so there is no invalidation path from
# the API on either panel; the TTL bounds any seed-driven drift.
CACHE_LIST_PREFIX = "list:user:permissions"
CACHE_ITEM_PREFIX = "item:user:permissions"


@router.get("/", response_model=ResponsePermission)
async def get_permissions(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="permission_view")),
    ] = None,
) -> ResponsePermission:
    """List the permissions of the catalog."""
    limit = 10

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

    offset = (page - 1) * limit

    count_query = select(func.count()).select_from(table_permission)
    total_count = (await db.execute(count_query)).scalar_one()
    total_pages = math.ceil(total_count / limit)

    data_result = await db.execute(
        select(table_permission).limit(limit).offset(offset)
    )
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
        await cache.set(
            cache_key,
            json.dumps(response.model_dump(mode="json")),
        )
    except Exception:
        pass
    # --- End store ---
    return response


@router.get("/code/{code}", response_model=ResponsePermission)
async def get_permission_by_code(
    db: Annotated[AsyncSession, Depends(get_db)],
    code: Annotated[str, Path(min_length=4, max_length=150)],
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="permission_view")),
    ] = None,
) -> ResponsePermission:
    """Return a single permission by its backend code."""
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

    result = await db.execute(
        select(table_permission).where(table_permission.backend_code == code)
    )
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Permission '{code}' not found in the system.",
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


@router.get("/{id}", response_model=ResponsePermission)
async def get_permission_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(ge=1)],
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="permission_view")),
    ] = None,
) -> ResponsePermission:
    """Return a single permission by its id."""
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

    result = await db.execute(
        select(table_permission).where(table_permission.id == id)
    )
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Permission with ID '{id}' not found in the system.",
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
