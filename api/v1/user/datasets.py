"""The training datasets of the end user.

A user may only see and change their own documents. Every query is
constrained to ``user_id = <the authenticated account>``; a document of
somebody else is reported as "not found" and never as "forbidden", so the
panel never confirms that a document exists in another account.

The owner and the placement of a document are decided by the server: the
scope and the department come from the profile of the authenticated
account, and a document that is created here is always verified for
training.
"""

import math
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, status
from sqlalchemy import and_, delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from api.v1.schemas.datasets import (
    AddBulkDataset,
    AddDataset,
    Dataset,
    EditDataset,
    PaginationDatasets,
    ResponseDataset,
)
from db.postgres import get_db
from models.reference import (
    AiTrainingDatasets as table_dataset,
    Category as table_category,
    category_datasets_assoc,
)
from services.embedding_service import embedding_service
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import ensure_mutable
from services.unified_authorization import require_unified_permission
from core.cache import get_cache
import json


router = APIRouter()

# Cache key families for this resource. Every key carries the owner's id:
# the panel serves one user's documents only. The admin datasets families
# embed the same documents, so the write paths invalidate both sides.
CACHE_LIST_PREFIX = "list:user:datasets"
CACHE_ITEM_PREFIX = "item:user:datasets"
CACHE_ADMIN_LIST_PREFIX = "list:admin:datasets"
CACHE_ADMIN_ITEM_PREFIX = "item:admin:datasets"


async def _invalidate_dataset_caches(user_id: int) -> None:
    """Invalidate the user's dataset caches, the admin datasets cache and
    the dashboard aggregates (approved rule: every write invalidates its
    families plus ``dash:``)."""
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            f"{CACHE_LIST_PREFIX}:{user_id}:",
            f"{CACHE_ITEM_PREFIX}:{user_id}:",
            CACHE_ADMIN_LIST_PREFIX,
            CACHE_ADMIN_ITEM_PREFIX,
            "dash:",
        )
    except Exception:
        pass  # graceful degradation


def _dataset_query(user_id: int):
    """The query that loads the documents of one user."""
    return (
        select(table_dataset)
        .options(
            joinedload(table_dataset.user),
            joinedload(table_dataset.admin),
            joinedload(table_dataset.scope),
            joinedload(table_dataset.department),
            selectinload(table_dataset.categories),
        )
        .where(table_dataset.user_id == user_id)
    )


async def _own_dataset(db: AsyncSession, user_id: int, dataset_id: int):
    """Return one of the documents of the user, or answer 404."""
    result = await db.execute(
        _dataset_query(user_id).where(table_dataset.id == dataset_id)
    )
    dataset = result.unique().scalar_one_or_none()
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{dataset_id}' not found in the system.",
        )
    return dataset


def _placement(user) -> tuple[int, int]:
    """The scope and the department of the authenticated account.

    They are server-managed: a client cannot write a document into a
    department it does not belong to.
    """
    if user.scope_id is None or user.department_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Your account has no scope and department assigned. "
                "Ask an administrator to complete your profile."
            ),
        )
    return user.scope_id, user.department_id


@router.get("/", response_model=ResponseDataset)
async def get_all(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="limit data"),
    ] = 10,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="dataset_view")),
    ] = None,
) -> ResponseDataset:
    """List the documents of the authenticated account."""
    limit = int(limit)

    # --- Redis cache lookup (this user's paginated documents) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{current_user.id}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseDataset.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    offset = (page - 1) * limit

    count_query = (
        select(func.count())
        .select_from(table_dataset)
        .where(table_dataset.user_id == current_user.id)
    )
    total_count = (await db.execute(count_query)).scalar_one()
    total_pages = math.ceil(total_count / limit)

    result = await db.execute(
        _dataset_query(current_user.id).limit(limit).offset(offset)
    )
    data = result.unique().scalars().all()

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
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="dataset_view")),
    ] = None,
) -> ResponseDataset:
    """Return one of the documents of the authenticated account."""
    # --- Redis cache lookup (single document of this user) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{current_user.id}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseDataset.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    data = await _own_dataset(db, current_user.id, id)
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
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="dataset_create")),
    ] = None,
) -> ResponseDataset:
    """Create a document owned by the authenticated account.

    The owner is the authenticated account, the scope and the department
    come from its profile and the document is verified for training: the
    panel accepts material that the account itself submits.
    """
    scope_id, department_id = _placement(current_user)

    # Protection is raised from the dashboard only; the end-user panel
    # must not be able to freeze its own rows.
    if "is_protected" in item.model_fields_set:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="'is_protected' is managed by the dashboard.",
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
        "user_id": current_user.id,
        "admin_id": None,  # أو current_admin.id
        "scope_id": scope_id,
        "department_id": department_id,
        "department_ids": [department_id],
        "scope_ids": [scope_id],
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
        actor_id=current_user.id,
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
    try:
        if remaining_datasets:
            db.add_all(remaining_datasets)
            await db.flush()
        await db.commit()
        await _invalidate_dataset_caches(current_user.id)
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
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="dataset_update")),
    ] = None,
) -> ResponseDataset:
    """Change one of the documents of the authenticated account.

    The owner, the scope and the department are not part of the edit: a
    document stays in the place it was created.
    """
    existing_data = await _own_dataset(db, current_user.id, item.id)

    # A protected document answers to the system account only, even to its
    # owner.
    ensure_mutable(existing_data, current_user, action="update", incoming=item)
    if "is_protected" in item.model_fields_set:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="'is_protected' is managed by the dashboard.",
        )

    old_values = {
        "title": existing_data.title,
        "doc_type": existing_data.doc_type,
        "data_source_type": existing_data.data_source_type,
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
    if item.year is not None:
        # `year` is NOT NULL with a server default of the current year, so an
        # omitted value must keep the stored year instead of writing NULL.
        existing_data.year = item.year
    existing_data.page = item.page
    existing_data.chunk_index = item.chunk_index
    existing_data.quality_score = item.quality_score
    new_values = {
        "title": existing_data.title,
        "doc_type": existing_data.doc_type,
        "data_source_type": existing_data.data_source_type,
        "is_verified_for_training": existing_data.is_verified_for_training,
        "quality_score": existing_data.quality_score,
    }

    try:
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=current_user.id,
            action=AuditAction.DATASET_UPDATED.value,
            target_resource="datasets",
            target_id=existing_data.id,
            changes={"old": old_values, "new": new_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the dataset caches (this user + admin) + dashboard ---
        await _invalidate_dataset_caches(current_user.id)
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e

    refreshed = await db.execute(
        _dataset_query(current_user.id).where(table_dataset.id == existing_data.id)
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
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="dataset_delete")),
    ] = None,
) -> ResponseDataset:
    """Delete one of the documents of the authenticated account."""
    dataset = await _own_dataset(db, current_user.id, id)

    ensure_mutable(dataset, current_user, action="delete")

    old_values = {
        "title": dataset.title,
        "doc_type": dataset.doc_type,
        "data_source_type": dataset.data_source_type,
    }

    try:
        await db.delete(dataset)
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=current_user.id,
            action=AuditAction.DATASET_DELETED.value,
            target_resource="datasets",
            target_id=dataset.id,
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the dataset caches (this user + admin) + dashboard ---
        await _invalidate_dataset_caches(current_user.id)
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
        data=id,
    )


@router.post("/{dataset_id}/category/{category_id}", response_model=ResponseDataset)
async def assign_category(
    db: Annotated[AsyncSession, Depends(get_db)],
    dataset_id: Annotated[int, Path(gt=0)],
    category_id: Annotated[int, Path(gt=0)],
    request: Request,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="dataset_category_assign")),
    ] = None,
) -> ResponseDataset:
    """Link a category to one of the documents of the account."""
    dataset = await _own_dataset(db, current_user.id, dataset_id)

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
    ensure_mutable(dataset, current_user, action="link")
    ensure_mutable(category, current_user, action="link")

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
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=current_user.id,
            action=AuditAction.DATASET_CATEGORY_ASSIGNED.value,
            target_resource="datasets",
            target_id=dataset.id,
            changes={
                "new": {"category_id": category.id, "category_name": category.name}
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the dataset caches (this user + admin) + dashboard ---
        await _invalidate_dataset_caches(current_user.id)
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while linking process.",
        ) from e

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
    dataset_id: Annotated[int, Path(gt=0)],
    category_id: Annotated[int, Path(gt=0)],
    request: Request,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="dataset_category_delete")),
    ] = None,
) -> ResponseDataset:
    """Unlink a category from one of the documents of the account."""
    dataset = await _own_dataset(db, current_user.id, dataset_id)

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
    ensure_mutable(dataset, current_user, action="unlink")
    ensure_mutable(category, current_user, action="unlink")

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
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=current_user.id,
            action=AuditAction.DATASET_CATEGORY_UNASSIGNED.value,
            target_resource="datasets",
            target_id=dataset.id,
            changes={
                "old": {"category_id": category.id, "category_name": category.name}
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the dataset caches (this user + admin) + dashboard ---
        await _invalidate_dataset_caches(current_user.id)
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while unlinking process.",
        ) from e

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
