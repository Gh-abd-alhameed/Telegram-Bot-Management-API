from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, field_validator, ValidationInfo, Field, ConfigDict
import html
import json
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import Category as table_category, Admin as SQLAlchemyAdmin
from db.postgres import get_db
from typing import Annotated, Literal
from services.authorization import require_permission

import math
from core.cache import get_cache
from services.unified_authorization import require_unified_permission

router = APIRouter()

# Cache key families for this resource. Category rows are embedded in the
# cached dataset responses as well, so a category write also invalidates
# the datasets family and the dashboard aggregates.
CACHE_LIST_PREFIX = "list:admin:categories"
CACHE_ITEM_PREFIX = "item:admin:categories"
CACHE_DATASETS_LIST_PREFIX = "list:admin:datasets"
CACHE_DATASETS_ITEM_PREFIX = "item:admin:datasets"


class Category(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    is_protected: bool = False


class PaginationCategory(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[Category] = []


class ResponseCategory(BaseModel):
    status: int
    message: str
    data: Category | list[Category] | PaginationCategory | int | None = None


@router.get("/", response_model=ResponseCategory)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="limit data"),
    ] = 10,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_unified_permission(permission_code="category_view")),
    ] = None,
) -> ResponseCategory:

    limit = int(limit)
    # --- Redis cache lookup (list of categories) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            cached_data = json.loads(cached)
            return ResponseCategory(
                status=200,
                message="success",
                data=PaginationCategory(
                    limit=10,
                    items=cached_data["items"],
                    total_count=cached_data["total_count"],
                    total_pages=cached_data["total_pages"],
                    page=cached_data["page"],
                ),
            )
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    offset = (page - 1) * limit
    count_query = select(func.count()).select_from(table_category)
    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one()

    total_pages = math.ceil(total_count / limit)
    data_query = select(table_category).limit(limit).offset(offset)
    data_result = await db.execute(data_query)
    data = data_result.scalars().all()

    response = ResponseCategory(
        status=200,
        message="success",
        data=PaginationCategory(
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