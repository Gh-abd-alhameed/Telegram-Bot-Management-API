from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from pydantic import BaseModel, field_validator, ValidationInfo, Field, ConfigDict
import html
import json
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import Category as table_category, Admin as SQLAlchemyAdmin
from db.postgres import get_db
from typing import Annotated, Literal
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import apply_protection_flag, ensure_mutable
import math
from core.cache import get_cache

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


class AddCategory(BaseModel):
    name: str = Field(min_length=2, max_length=100, examples=["HR"])
    is_protected: bool = False

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            return html.escape(value.strip())
        return value


class EditCategory(BaseModel):
    id: int = Field(gt=0, examples=[1])
    name: str = Field(min_length=2, max_length=100, examples=["HR"])
    is_protected: bool | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("name", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            return html.escape(value.strip())
        return value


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
        Depends(require_permission(permission_code="category_view")),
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


@router.get("/{id}", response_model=ResponseCategory)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="category_view")),
    ] = None,
) -> ResponseCategory:
    # --- Redis cache lookup (single category) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseCategory.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = select(table_category).where(table_category.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    response = ResponseCategory(status=200, message="success", data=data)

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


@router.post("/", response_model=ResponseCategory)
async def add(
    item: AddCategory,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="category_create")),
    ] = None,
) -> ResponseCategory:
    try:
        new_data = table_category(name=item.name, is_protected=item.is_protected)
        db.add(new_data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.CATEGORY_CREATED.value,
            target_resource="categories",
            target_id=new_data.id,
            changes={
                "new": {
                    "name": new_data.name,
                }
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the categories cache (list + details),
        #     the dataset responses that embed categories, and the
        #     dashboard aggregates ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                CACHE_DATASETS_LIST_PREFIX,
                CACHE_DATASETS_ITEM_PREFIX,
                "list:user:datasets",
                "item:user:datasets",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---

        await db.refresh(new_data)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e
    return ResponseCategory(
        data=new_data,
        status=200,
        message="Item added successfully.",
    )


@router.put("/", response_model=ResponseCategory)
async def edit(
    item: EditCategory,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="category_update")),
    ] = None,
) -> ResponseCategory:
    query = select(table_category).where(table_category.id == item.id)
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if not existing_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID '{item.id}' not previously registered in the system.",
        )

    # Protected categories answer to the system account only.
    ensure_mutable(existing_data, user, action="update", incoming=item)

    old_values = {
        "name": existing_data.name,
    }
    existing_data.name = item.name
    apply_protection_flag(existing_data, item)
    new_values = {
        "name": existing_data.name,
    }
    try:
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.CATEGORY_UPDATED.value,
            target_resource="categories",
            target_id=existing_data.id,
            changes={"old": old_values, "new": new_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the categories cache (list + details),
        #     the dataset responses that embed categories, and the
        #     dashboard aggregates ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                CACHE_DATASETS_LIST_PREFIX,
                CACHE_DATASETS_ITEM_PREFIX,
                "list:user:datasets",
                "item:user:datasets",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---

        await db.refresh(existing_data)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e
    return ResponseCategory(
        data=existing_data,
        status=200,
        message="Item updated successfully.",
    )


@router.delete("/{id}", response_model=ResponseCategory)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="category_delete")),
    ] = None,
) -> ResponseCategory:
    query = select(table_category).where(table_category.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    ensure_mutable(data, user, action="delete")
    old_values = {
        "name": data.name,
    }
    try:
        await db.delete(data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.CATEGORY_DELETED.value,
            target_resource="categories",
            target_id=data.id,
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the categories cache (list + details),
        #     the dataset responses that embed categories, and the
        #     dashboard aggregates ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                CACHE_DATASETS_LIST_PREFIX,
                CACHE_DATASETS_ITEM_PREFIX,
                "list:user:datasets",
                "item:user:datasets",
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
    return ResponseCategory(
        status=200,
        message=f"Item with ID '{id}' deleted successfully.",
        data=data.id,
    )
