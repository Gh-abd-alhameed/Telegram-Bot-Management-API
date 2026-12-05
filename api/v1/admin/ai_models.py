"""Admin API for AI Models."""

import json

from fastapi import APIRouter, Depends, HTTPException, Query, Path, Request
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from models.reference import (
    AiModel as table_ai_model,
    AiServer as table_ai_server,
    Admin as SQLAlchemyAdmin,
)
from db.postgres import get_db
from typing import Annotated

from services.authorization import require_permission
from services.protection import ensure_mutable, apply_protection_flag
from services.audit_service import _audit
from core.enums import AuditAction
from core.cache import get_cache

from api.v1.schemas.ai_models import (
    AddAiModel,
    EditAiModel,
    AiModelResponse,
    PaginationAiModels,
    ResponseAiModels,
    ResponseAiModelsList,
)

router = APIRouter()

AI_SERVERS_LIST_PREFIX = "list:admin:ai-servers"
AI_SERVERS_ITEM_PREFIX = "item:admin:ai-servers"
CACHE_DASH_PREFIX = "dash:"


async def _invalidate_ai_servers_caches() -> None:
    """Invalidate AI model caches after any AI server write.

    Model responses embed ``server_name``, so a server create/update/delete
    can change the cached model payloads.
    """
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            AI_SERVERS_LIST_PREFIX,
            AI_SERVERS_ITEM_PREFIX,
            CACHE_DASH_PREFIX,
        )
    except Exception:
        pass


# Cache key families for this resource.
CACHE_LIST_PREFIX = "list:admin:ai-models"
CACHE_ITEM_PREFIX = "item:admin:ai-models"


async def _invalidate_caches(*prefix: str) -> None:
    """Invalidate relevant caches after a write operation."""
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(*prefix)
    except Exception:
        pass


# ──────────────────────────────────────────────────────────────
# GET / - List all AI models
# ──────────────────────────────────────────────────────────────


@router.get("/", response_model=ResponseAiModelsList)
async def list_ai_models(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_model_view")),
    ] = None,
) -> ResponseAiModelsList:
    """List all AI models with pagination."""

    # --- Redis cache lookup (list of AI models) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            cached_data = json.loads(cached)
            return ResponseAiModelsList(
                status=200,
                message="success",
                data=PaginationAiModels(
                    total_count=cached_data["total_count"],
                    page=page,
                    limit=limit,
                    total_pages=cached_data["total_pages"],
                    items=cached_data["items"],
                ),
            )
    except Exception:
        pass  # graceful degradation: Redis failure never stops the endpoint
    # --- End cache lookup ---

    offset = (page - 1) * limit

    # Get total count
    count_result = await db.execute(select(func.count()).select_from(table_ai_model))
    total_count = count_result.scalar_one()

    # Get paginated results with server info
    result = await db.execute(
        select(table_ai_model)
        .options(joinedload(table_ai_model.server))
        .order_by(table_ai_model.id)
        .offset(offset)
        .limit(limit)
    )
    models = result.unique().scalars().all()

    total_pages = (total_count + limit - 1) // limit if total_count > 0 else 0

    # Build response with server names
    items = []
    for model in models:
        items.append(
            AiModelResponse(
                id=model.id,
                model_identifier=model.model_identifier,
                backend_model_name=model.backend_model_name,
                server_id=model.server_id,
                server_name=model.server.name if model.server else "Unknown",
                model_capability=model.model_capability,
                max_context_tokens=model.max_context_tokens,
                owned_by=model.owned_by,
                is_enabled=model.is_enabled,
                is_protected=model.is_protected,
            )
        )

    response = ResponseAiModelsList(
        status=200,
        message="success",
        data=PaginationAiModels(
            total_count=total_count,
            page=page,
            limit=limit,
            total_pages=total_pages,
            items=items,
        ),
    )

    # --- Redis cache store ---
    try:
        cache = await get_cache()
        await cache.set(
            cache_key,
            json.dumps(response.model_dump(mode="json"), default=str),
        )
    except Exception:
        pass
    # --- End store ---

    return response


# ──────────────────────────────────────────────────────────────
# GET /{id} - Get a specific AI model
# ──────────────────────────────────────────────────────────────


@router.get("/{id}", response_model=ResponseAiModels)
async def get_ai_model(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: int = Path(gt=0),
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_model_view")),
    ] = None,
) -> ResponseAiModels:
    """Get details of a specific AI model."""

    # --- Redis cache lookup (single AI model) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseAiModels.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    model = await db.get(table_ai_model, id)
    if not model:
        raise HTTPException(
            status_code=404,
            detail=f"AI Model with ID '{id}' not found.",
        )

    # Reload with server info
    result = await db.execute(
        select(table_ai_model)
        .options(joinedload(table_ai_model.server))
        .where(table_ai_model.id == id)
    )
    model = result.unique().scalar_one()

    response = AiModelResponse(
        id=model.id,
        model_identifier=model.model_identifier,
        backend_model_name=model.backend_model_name,
        server_id=model.server_id,
        server_name=model.server.name if model.server else "Unknown",
        model_capability=model.model_capability,
        max_context_tokens=model.max_context_tokens,
        owned_by=model.owned_by,
        is_enabled=model.is_enabled,
        is_protected=model.is_protected,
    )

    # --- Redis cache store ---
    try:
        cache = await get_cache()
        await cache.set(
            cache_key,
            json.dumps(response.model_dump(mode="json"), default=str),
        )
    except Exception:
        pass
    # --- End store ---

    return ResponseAiModels(
        status=200,
        message="success",
        data=response,
    )


# ──────────────────────────────────────────────────────────────
# POST / - Create a new AI model
# ──────────────────────────────────────────────────────────────


@router.post("/", response_model=ResponseAiModels)
async def create_ai_model(
    item: AddAiModel,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_model_create")),
    ] = None,
) -> ResponseAiModels:
    """Create a new AI model."""

    # Validate server_id exists
    server = await db.get(table_ai_server, item.server_id)
    if not server:
        raise HTTPException(
            status_code=404,
            detail=f"Server with ID '{item.server_id}' not found.",
        )

    # Check for duplicate model_identifier
    existing = await db.execute(
        select(table_ai_model).where(
            table_ai_model.model_identifier == item.model_identifier
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail=f"AI Model with identifier '{item.model_identifier}' already exists.",
        )

    # Create the model
    model = table_ai_model(
        model_identifier=item.model_identifier,
        backend_model_name=item.backend_model_name,
        server_id=item.server_id,
        model_capability=item.model_capability,
        max_context_tokens=item.max_context_tokens,
        owned_by=item.owned_by,
        is_enabled=item.is_enabled,
        is_protected=item.is_protected,
    )

    db.add(model)
    await db.flush()

    await _audit(
        db,
        actor_type="admin",
        actor_id=user.id,
        action=AuditAction.MODEL_CREATED.value,
        target_resource="ai_models",
        target_id=model.id,
        changes={
            "model_identifier": model.model_identifier,
            "backend_model_name": model.backend_model_name,
            "server_id": model.server_id,
            "model_capability": model.model_capability,
            "max_context_tokens": model.max_context_tokens,
            "owned_by": model.owned_by,
            "is_enabled": model.is_enabled,
            "is_protected": model.is_protected,
        },
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        status_code=200,
    )
    await db.commit()

    # Invalidate caches
    await _invalidate_caches(
        CACHE_LIST_PREFIX,
        CACHE_ITEM_PREFIX,
        CACHE_DASH_PREFIX,
    )
    await _invalidate_ai_servers_caches()
    # Reload with server info for response
    result = await db.execute(
        select(table_ai_model)
        .options(joinedload(table_ai_model.server))
        .where(table_ai_model.id == model.id)
    )
    model = result.unique().scalar_one()

    response = AiModelResponse(
        id=model.id,
        model_identifier=model.model_identifier,
        backend_model_name=model.backend_model_name,
        server_id=model.server_id,
        server_name=model.server.name if model.server else "Unknown",
        model_capability=model.model_capability,
        max_context_tokens=model.max_context_tokens,
        owned_by=model.owned_by,
        is_enabled=model.is_enabled,
        is_protected=model.is_protected,
    )

    return ResponseAiModels(
        status=200,
        message="AI Model created successfully.",
        data=response,
    )


# ──────────────────────────────────────────────────────────────
# PATCH / - Update an existing AI model (all fields optional)
# ──────────────────────────────────────────────────────────────


@router.patch("/", response_model=ResponseAiModels)
async def update_ai_model(
    item: EditAiModel,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_model_update")),
    ] = None,
) -> ResponseAiModels:
    """Update an existing AI model (PATCH). All fields are optional."""

    # Ensure the model exists
    model = await db.get(table_ai_model, item.id)
    if not model:
        raise HTTPException(
            status_code=404,
            detail=f"AI Model with ID '{item.id}' not found.",
        )

    # Ensure the model is mutable (not protected) for updates
    ensure_mutable(model, user, action="update", incoming=item)

    # Capture old values before update
    old_values = {
        "model_identifier": model.model_identifier,
        "backend_model_name": model.backend_model_name,
        "server_id": model.server_id,
        "model_capability": model.model_capability,
        "max_context_tokens": model.max_context_tokens,
        "owned_by": model.owned_by,
        "is_enabled": model.is_enabled,
        "is_protected": model.is_protected,
    }

    # Apply protection flag if needed
    apply_protection_flag(model, item)

    # Update only the fields that were actually sent
    update_data = item.model_dump(exclude_unset=True, exclude_none=True)

    # Handle server_id change - validate new server exists
    if "server_id" in update_data:
        new_server = await db.get(table_ai_server, update_data["server_id"])
        if not new_server:
            raise HTTPException(
                status_code=404,
                detail=f"Server with ID '{update_data['server_id']}' not found.",
            )

    # Apply updates
    for field, value in update_data.items():
        if hasattr(model, field):
            setattr(model, field, value)

    await db.flush()

    # Prepare new values for audit
    new_values = {
        "model_identifier": model.model_identifier,
        "backend_model_name": model.backend_model_name,
        "server_id": model.server_id,
        "model_capability": model.model_capability,
        "max_context_tokens": model.max_context_tokens,
        "owned_by": model.owned_by,
        "is_enabled": model.is_enabled,
        "is_protected": model.is_protected,
    }

    await _audit(
        db,
        actor_type="admin",
        actor_id=user.id,
        action=AuditAction.MODEL_UPDATED.value,
        target_resource="ai_models",
        target_id=model.id,
        changes={
            "old": old_values,
            "new": new_values,
        },
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        status_code=200,
    )
    await db.commit()

    # Invalidate caches
    await _invalidate_caches(
        CACHE_LIST_PREFIX,
        CACHE_ITEM_PREFIX,
        CACHE_DASH_PREFIX,
    )
    await _invalidate_ai_servers_caches()
    # Reload with server info for response
    result = await db.execute(
        select(table_ai_model)
        .options(joinedload(table_ai_model.server))
        .where(table_ai_model.id == model.id)
    )
    model = result.unique().scalar_one()

    response = AiModelResponse(
        id=model.id,
        model_identifier=model.model_identifier,
        backend_model_name=model.backend_model_name,
        server_id=model.server_id,
        server_name=model.server.name if model.server else "Unknown",
        model_capability=model.model_capability,
        max_context_tokens=model.max_context_tokens,
        owned_by=model.owned_by,
        is_enabled=model.is_enabled,
        is_protected=model.is_protected,
    )

    return ResponseAiModels(
        status=200,
        message="AI Model updated successfully.",
        data=response,
    )


# ──────────────────────────────────────────────────────────────
# DELETE /{id} - Delete an AI model
# ──────────────────────────────────────────────────────────────


@router.delete("/{id}", response_model=ResponseAiModels)
async def delete_ai_model(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: int = Path(gt=0),
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_model_delete")),
    ] = None,
) -> ResponseAiModels:
    """Delete an AI model."""

    query = select(table_ai_model).where(table_ai_model.id == id)
    result = await db.execute(query)
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(
            status_code=404,
            detail=f"AI Model with ID '{id}' not found.",
        )

    # Ensure the model is mutable (not protected) for deletion
    ensure_mutable(model, user, action="delete")

    # Capture old values for audit
    old_values = {
        "model_identifier": model.model_identifier,
        "backend_model_name": model.backend_model_name,
        "server_id": model.server_id,
        "model_capability": model.model_capability,
        "max_context_tokens": model.max_context_tokens,
        "owned_by": model.owned_by,
        "is_enabled": model.is_enabled,
        "is_protected": model.is_protected,
    }

    await _audit(
        db,
        actor_type="admin",
        actor_id=user.id,
        action=AuditAction.MODEL_DELETED.value,
        target_resource="ai_models",
        target_id=model.id,
        changes={
            "old": old_values,
        },
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        status_code=200,
    )

    await db.delete(model)
    await db.commit()

    # Invalidate caches
    await _invalidate_caches(
        CACHE_LIST_PREFIX,
        CACHE_ITEM_PREFIX,
        CACHE_DASH_PREFIX,
    )
    await _invalidate_ai_servers_caches()
    return ResponseAiModels(
        status=200,
        message="AI Model deleted successfully.",
        data=id,
    )
