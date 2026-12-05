"""The API-key roles a user may link to their own keys.

The panel is read-only: the roles are managed from the dashboard. A user
may look at them so that they can pick one for a key of their own.
"""

import math
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.v1.schemas.api_keys import ApiKeyRoleResponse
from db.postgres import get_db
from models.reference import ApiKeyRole as table_api_key_role
from services.unified_authorization import require_unified_permission
from core.cache import get_cache
import json


router = APIRouter()

# Cache key families for this read-only catalog. The content is identical
# for every permitted caller, so the keys carry no user_id. The catalog is
# managed from the dashboard: the admin write paths invalidate these
# families (see api/v1/admin/api_key_roles.py).
CACHE_LIST_PREFIX = "list:user:api-key-roles"
CACHE_ITEM_PREFIX = "item:user:api-key-roles"


class PaginationApiKeyRoles(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[ApiKeyRoleResponse] = []


class ResponseApiKeyRole(BaseModel):
    status: int
    message: str
    data: (
        ApiKeyRoleResponse
        | list[ApiKeyRoleResponse]
        | PaginationApiKeyRoles
        | int
        | None
    ) = None


@router.get("/", response_model=ResponseApiKeyRole)
async def get_roles(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="api_key_role_view")),
    ] = None,
) -> ResponseApiKeyRole:
    """List the API-key roles of the system."""
    limit = 10

    # --- Redis cache lookup (paginated API-key roles) ---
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
    total_count = (await db.execute(count_query)).scalar_one()
    total_pages = math.ceil(total_count / limit)

    data_result = await db.execute(
        select(table_api_key_role).limit(limit).offset(offset)
    )
    data = data_result.scalars().all()

    response = ResponseApiKeyRole(
        status=200,
        message="success",
        data=PaginationApiKeyRoles(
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
async def get_role_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(ge=1)],
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="api_key_role_view")),
    ] = None,
) -> ResponseApiKeyRole:
    """Return a single API-key role."""
    # --- Redis cache lookup (single API-key role) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseApiKeyRole.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    result = await db.execute(
        select(table_api_key_role).where(table_api_key_role.id == id)
    )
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
