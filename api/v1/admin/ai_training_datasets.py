from typing import Annotated , Literal
import html
import math

from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from sqlalchemy import select, func, and_, insert, delete
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from api.v1.schemas.datasets import (
    AddDataset,
    AddBulkDataset,
    Dataset,
    EditDataset,
    PaginationDatasets,
    ResponseDataset,
)
from models.reference import (
    Admin as SQLAlchemyAdmin,
    AiTrainingDatasets as table_dataset,
    Category as table_category,
    category_datasets_assoc,
)
from db.postgres import get_db
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import apply_protection_flag, ensure_mutable
from services.embedding_service import embedding_service
from core.cache import get_cache
import json


router = APIRouter()

# Cache key families for this resource. Dataset rows feed most dashboard
# KPIs, trends and alerts, so every write also invalidates the dashboard
# aggregates.
CACHE_LIST_PREFIX = "list:admin:datasets"
CACHE_ITEM_PREFIX = "item:admin:datasets"


# --- Query Helper: dual loading strategy ---
# many-to-many (categories) -> selectinload | single item (owners/scope/department) -> joinedload
def _dataset_query():
    return select(table_dataset).options(
        joinedload(table_dataset.user),
        joinedload(table_dataset.admin),
        joinedload(table_dataset.scope),
        joinedload(table_dataset.department),
        selectinload(table_dataset.categories),
    )


# --- CRUD Operations ---
@router.get("/", response_model=ResponseDataset)
async def get_all(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="limit data"),
    ] = 10,
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="dataset_view")),
    ] = None,
) -> ResponseDataset:
    limit = int(limit)

    # --- Redis cache lookup (paginated datasets) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseDataset.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    offset = (page - 1) * limit

    count_query = select(func.count()).select_from(table_dataset)
    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one()

    total_pages = math.ceil(total_count / limit)
    data_result = await db.execute(_dataset_query().limit(limit).offset(offset))
    data = data_result.unique().scalars().all()

    response = ResponseDataset(
        status=200,
        message="success",
        data=PaginationDatasets(
            total_count=total_count,
            page=page,
            limit=limit,
            total_pages=total_pages,
            items=data,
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


@router.get("/{id}", response_model=ResponseDataset)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="dataset_view")),
    ] = None,
) -> ResponseDataset:
    # --- Redis cache lookup (single dataset) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseDataset.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    result = await db.execute(_dataset_query().where(table_dataset.id == id))
    data = result.unique().scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    response = ResponseDataset(status=200, message="success", data=data)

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


@router.post("/", response_model=ResponseDataset)
async def add(
    item: AddBulkDataset,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="dataset_create")),
    ] = None,
) -> ResponseDataset:
    """Create a dataset owned by the authenticated admin.

    A row must have exactly one owner. This route always writes ``admin_id``;
    the user-panel route writes ``user_id`` instead. ChromaDB indexing is
    intentionally not part of this write path.

    The dashboard names the scope and the department itself, so they are
    required here even though the shared schema leaves them optional.
    """
    if item.scope_id is None or item.department_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A scope and a department are required on this panel.",
        )
    if item.department_ids is None or item.scope_ids is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The lists of departments and scopes are required.",
        )

    texts = [f"{chunk.title} - {chunk.content}" for chunk in item.chunks]

    try:
        content_vector = embedding_service.embed_batch(texts)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate embeddings for dataset chunks.",
        ) from e

    common_values = {
        "data_source_type": item.data_source_type,
        "source": item.source,
        "source_url_or_path": item.source_url_or_path,
        "doc_type": item.doc_type,
        "user_id": None,
        "admin_id": current_admin.id,  # أو current_admin.id
        "scope_id": item.scope_id,
        "department_id": item.department_id,
        "department_ids": item.department_ids,
        "scope_ids": item.scope_ids,
        "is_protected": item.is_protected,
    }
    if item.year is not None:
        common_values["year"] = item.year

    first_chunk = item.chunks[0]
    first_vector = content_vector[0]

    parent_dataset = table_dataset(
        **common_values,
        title=first_chunk.title,
        content=first_chunk.content,
        content_vector=first_vector,
        page=first_chunk.page,
        chunk_index=0,
        parent_document_id=None,  # إجباري None لأول قطعة لتجنب خطأ المفتاح الأجنبي
        is_verified_for_training=first_chunk.is_verified_for_training,
        quality_score=first_chunk.quality_score,
    )
    db.add(parent_dataset)
    await db.flush()
    await _audit(
        db,
        actor_type="admin",
        actor_id=current_admin.id,
        action=AuditAction.DATASET_CREATED.value,
        target_resource="training_datasets",
        target_id=parent_dataset.id,
        changes={
            "new": {
                "doc_type": parent_dataset.doc_type,
                "data_source_type": parent_dataset.data_source_type,
                "scope_id": parent_dataset.scope_id,
                "department_id": parent_dataset.department_id,
            }
        },
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        status_code=200,
    )
    parent_id = parent_dataset.id

    remaining_datasets = []
    for idx, (chunk, vector) in enumerate(
        zip(item.chunks[1:], content_vector[1:]), start=1
    ):
        dataset_values = {
            **common_values,
            "title": chunk.title,
            "content": chunk.content,
            "content_vector": vector,
            "page": chunk.page,
            "chunk_index": idx,
            "parent_document_id": parent_id,  # المعرف الحقيقي الناتج من flush
            "is_verified_for_training": chunk.is_verified_for_training,
            "quality_score": chunk.quality_score,
        }

        remaining_datasets.append(table_dataset(**dataset_values))

    # Omit `year` when it was not supplied so the database server default
    # (the current year) applies instead of writing NULL.

    try:
        if remaining_datasets:
            db.add_all(remaining_datasets)
            await db.flush()

        await db.commit()
        # --- Invalidate the datasets cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:"
            )
        except Exception:
            pass
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error occurred while saving data to the database. ||  {e}",
        ) from e
    return ResponseDataset(
        data=None,
        status=200,
        message="Item added successfully.",
    )


@router.put("/", response_model=ResponseDataset)
async def edit(
    item: EditDataset,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="dataset_update")),
    ] = None,
) -> ResponseDataset:
    if item.scope_id is None or item.department_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="A scope and a department are required on this panel.",
        )
    if item.department_ids is None or item.scope_ids is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The lists of departments and scopes are required.",
        )

    result = await db.execute(_dataset_query().where(table_dataset.id == item.id))
    existing_data = result.unique().scalar_one_or_none()
    if not existing_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID '{item.id}' not previously registered in the system.",
        )

    # Protected documents answer to the system account only.
    ensure_mutable(existing_data, current_admin, action="update", incoming=item)

    old_values = {
        "title": existing_data.title,
        "doc_type": existing_data.doc_type,
        "data_source_type": existing_data.data_source_type,
        "scope_id": existing_data.scope_id,
        "department_id": existing_data.department_id,
        "is_verified_for_training": existing_data.is_verified_for_training,
        "quality_score": existing_data.quality_score,
    }
    existing_data.data_source_type = item.data_source_type
    existing_data.source = item.source
    existing_data.source_url_or_path = item.source_url_or_path
    existing_data.title = item.title
    existing_data.content = item.content
    existing_data.content_vector = embedding_service.embed(item.content)
    existing_data.doc_type = item.doc_type
    existing_data.scope_id = item.scope_id
    existing_data.department_id = item.department_id
    existing_data.department_ids = item.department_ids
    existing_data.scope_ids = item.scope_ids
    if item.year is not None:
        # `year` is NOT NULL with a server default of the current year, so an
        # omitted value must keep the stored year instead of writing NULL.
        existing_data.year = item.year
    existing_data.page = item.page
    existing_data.chunk_index = item.chunk_index
    existing_data.is_verified_for_training = item.is_verified_for_training
    existing_data.quality_score = item.quality_score
    apply_protection_flag(existing_data, item)
    new_values = {
        "title": existing_data.title,
        "doc_type": existing_data.doc_type,
        "data_source_type": existing_data.data_source_type,
        "scope_id": existing_data.scope_id,
        "department_id": existing_data.department_id,
        "is_verified_for_training": existing_data.is_verified_for_training,
        "quality_score": existing_data.quality_score,
    }

    try:
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=current_admin.id,
            action=AuditAction.DATASET_UPDATED.value,
            target_resource="training_datasets",
            target_id=existing_data.id,
            changes={"old": old_values, "new": new_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the datasets cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:"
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

    refreshed = await db.execute(
        _dataset_query().where(table_dataset.id == existing_data.id)
    )
    updated_dataset = refreshed.unique().scalar_one()

    return ResponseDataset(
        data=updated_dataset,
        status=200,
        message="Item updated successfully.",
    )


@router.delete("/{id}", response_model=ResponseDataset)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="dataset_delete")),
    ] = None,
) -> ResponseDataset:
    query = select(table_dataset).where(table_dataset.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )

    ensure_mutable(data, current_admin, action="delete")
    old_values = {
        "title": data.title,
        "doc_type": data.doc_type,
        "data_source_type": data.data_source_type,
        "scope_id": data.scope_id,
        "department_id": data.department_id,
    }

    try:
        await db.delete(data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=current_admin.id,
            action=AuditAction.DATASET_DELETED.value,
            target_resource="training_datasets",
            target_id=data.id,
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the datasets cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:"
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
    return ResponseDataset(
        status=200,
        message=f"Item with ID '{id}' deleted successfully.",
        data=data.id,
    )


# --- Many-to-Many Linking Routes (linking only via dedicated Routes) ---
@router.post("/{dataset_id}/category/{category_id}", response_model=ResponseDataset)
async def assign_category(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    dataset_id: Annotated[int, Path(gt=0)],
    category_id: Annotated[int, Path(gt=0)],
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="dataset_category_assign")),
    ] = None,
) -> ResponseDataset:
    dataset = (
        await db.execute(select(table_dataset).where(table_dataset.id == dataset_id))
    ).scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document with ID '{dataset_id}' not found in the system.",
        )

    category = (
        await db.execute(select(table_category).where(table_category.id == category_id))
    ).scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID '{category_id}' not found in the system.",
        )

    # Linking touches both sides: a protected document or a protected
    # category answers to the system account only.
    ensure_mutable(dataset, current_admin, action="link")
    ensure_mutable(category, current_admin, action="link")

    # Duplicate check: 400 instead of 500 when already linked
    existing_link = (
        await db.execute(
            select(category_datasets_assoc).where(
                and_(
                    category_datasets_assoc.c.dataset_id == dataset.id,
                    category_datasets_assoc.c.category_id == category.id,
                )
            )
        )
    ).scalar_one_or_none()
    if existing_link:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This category is already linked to this document.",
        )

    try:
        await db.execute(
            insert(category_datasets_assoc).values(
                dataset_id=dataset.id, category_id=category.id
            )
        )
        await _audit(
            db,
            actor_type="admin",
            actor_id=current_admin.id,
            action=AuditAction.DATASET_CATEGORY_ASSIGNED.value,
            target_resource="training_datasets",
            target_id=dataset.id,
            changes={
                "new": {
                    "category_id": category.id,
                    "category_name": category.name,
                }
            },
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

    # --- Invalidate the datasets cache (list + details): the linked
    #     categories are embedded in the cached responses ---
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:")
    except Exception:
        pass
    # --- End invalidate ---
    return ResponseDataset(
        status=200,
        message="Category linked to document successfully.",
        data=category.id,
    )


@router.delete(
    "/{dataset_id}/category/{category_id}",
    response_model=ResponseDataset,
)
async def unassign_category(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    dataset_id: Annotated[int, Path(gt=0)],
    category_id: Annotated[int, Path(gt=0)],
    current_admin: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="dataset_category_delete")),
    ] = None,
) -> ResponseDataset:
    dataset = (
        await db.execute(select(table_dataset).where(table_dataset.id == dataset_id))
    ).scalar_one_or_none()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document with ID '{dataset_id}' not found in the system.",
        )
    category = (
        await db.execute(select(table_category).where(table_category.id == category_id))
    ).scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with ID '{category_id}' not found in the system.",
        )
    # Unlinking touches both sides: a protected document or a protected
    # category answers to the system account only.
    ensure_mutable(dataset, current_admin, action="unlink")
    ensure_mutable(category, current_admin, action="unlink")
    try:
        result = await db.execute(
            delete(category_datasets_assoc).where(
                and_(
                    category_datasets_assoc.c.dataset_id == dataset.id,
                    category_datasets_assoc.c.category_id == category.id,
                )
            )
        )
        deleted = result.rowcount
        await _audit(
            db,
            actor_type="admin",
            actor_id=current_admin.id,
            action=AuditAction.DATASET_CATEGORY_UNASSIGNED.value,
            target_resource="training_datasets",
            target_id=dataset.id,
            changes={
                "old": {
                    "category_id": category.id,
                    "category_name": category.name,
                }
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred during unlinking process.",
        ) from e

    # --- Invalidate the datasets cache (list + details): the linked
    #     categories are embedded in the cached responses ---
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:")
    except Exception:
        pass
    # --- End invalidate ---

    if deleted == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This category is not linked to this document.",
        )

    return ResponseDataset(
        status=200,
        message="Category unlinked from document successfully.",
        data=category.id,
    )
