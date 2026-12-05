"""The roles as the end user sees them.

The panel is read-only: the roles are managed from the dashboard. A user
may look at the roles and at the permissions they grant, so that the
reason for a refused request is visible.
"""

import math
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from api.v1.schemas.common import (
    PaginationRoles,
    ResponseRole,
    RoleWithPermissions,
)
from db.postgres import get_db
from models.reference import Role as table_role
from services.unified_authorization import require_unified_permission
from core.cache import get_cache
import json


router = APIRouter()

# Cache key families for this read-only catalog. The content is identical
# for every permitted caller, so the keys carry no user_id. The catalog is
# managed from the dashboard: the admin write paths invalidate these
# families (see api/v1/admin/roles.py and role_permissions.py).
CACHE_LIST_PREFIX = "list:user:roles"
CACHE_ITEM_PREFIX = "item:user:roles"


def _role_query():
    """Load a role together with the permissions it grants."""
    return select(table_role).options(selectinload(table_role.permissions))


@router.get("/", response_model=ResponseRole)
async def get_roles(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="role_view")),
    ] = None,
) -> ResponseRole:
    """List the roles of the system."""
    limit = 10

    # --- Redis cache lookup (paginated roles) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseRole.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    offset = (page - 1) * limit

    count_query = select(func.count()).select_from(table_role)
    total_count = (await db.execute(count_query)).scalar_one()
    total_pages = math.ceil(total_count / limit)

    data_result = await db.execute(
        _role_query().limit(limit).offset(offset)
    )
    data = data_result.unique().scalars().all()

    response = ResponseRole(
        status=200,
        message="success",
        data=PaginationRoles(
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


@router.get("/{id}", response_model=ResponseRole)
async def get_role_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(ge=1)],
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="role_view")),
    ] = None,
) -> ResponseRole:
    """Return a single role together with its permissions."""
    # --- Redis cache lookup (single role with permissions) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseRole.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    result = await db.execute(_role_query().where(table_role.id == id))
    data = result.unique().scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{id}' not found in the system.",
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
