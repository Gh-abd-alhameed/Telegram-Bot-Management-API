from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from app_logging import logger
from pydantic import (
    BaseModel,
    field_validator,
    ValidationInfo,
    Field,
    ConfigDict,
    field_serializer,
)
import html
import json
from sqlalchemy.orm import selectinload
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import AiServer as table_ai_server, Admin as SQLAlchemyAdmin
from db.postgres import get_db
from typing import Annotated, Literal
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import apply_protection_flag, ensure_mutable
from helper.utils import mask_secret
from core.cache import get_cache


# Cross-invalidation: AI models embed server_name, so any server write also
# invalidates the ai-models cache families (list + item + dashboard).
AI_MODELS_LIST_PREFIX = "list:admin:ai-models"
AI_MODELS_ITEM_PREFIX = "item:admin:ai-models"
AI_MODELS_DASH_PREFIX = "dash:"


async def _invalidate_ai_models_caches() -> None:
    """Invalidate AI model caches after any AI server write.

    Model responses embed ``server_name``, so a server create/update/delete
    can change the cached model payloads.
    """
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            AI_MODELS_LIST_PREFIX,
            AI_MODELS_ITEM_PREFIX,
            AI_MODELS_DASH_PREFIX,
        )
    except Exception:
        pass


router = APIRouter()

# Cache key families for this resource. AI server rows feed the dashboard
# KPIs, so every write also invalidates the dashboard aggregates.
CACHE_LIST_PREFIX = "list:admin:ai-servers"
CACHE_ITEM_PREFIX = "item:admin:ai-servers"


class AiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    model_identifier: str
    backend_model_name: str
    server_id: int
    model_capability: Literal["chat", "embeddings", "both"]
    max_context_tokens: int = 0
    owned_by: str
    is_enabled: bool = True
    is_protected: bool = False

class AiServer(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    provider_type: str
    base_url: str
    api_key: str | None
    is_active: bool
    timeout_seconds: int
    priority: int
    is_protected: bool = False
    

    @field_serializer("api_key")
    def _mask_api_key(self, value: str | None) -> str | None:
        """The upstream provider key is a secret and is never returned."""
        return mask_secret(value)

class AiServerWithModels(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    provider_type: str
    base_url: str
    api_key: str | None
    is_active: bool
    timeout_seconds: int
    priority: int
    is_protected: bool = False
    models: list[AiModel] | None = []

    @field_serializer("api_key")
    def _mask_api_key(self, value: str | None) -> str | None:
        """The upstream provider key is a secret and is never returned."""
        return mask_secret(value)



class AddAiServer(BaseModel):
    name: str = Field(min_length=2, max_length=100, examples=["Local vLLM Server"])
    provider_type: str = Field(
        max_length=50,
        examples=["openai_compatible"],
    )
    base_url: str = Field(
        min_length=10,
        examples=["http://192.168.1.50:8000/v1"],
    )
    api_key: str | None = Field(
        max_length=255,
        examples=["sk-1234567890abcdef"],
        default=None,
    )
    is_active: bool = Field(default=True)
    timeout_seconds: int = Field(gt=0, examples=[60])
    priority: int = Field(ge=0, examples=[1])
    is_protected: bool = Field(default=False)

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            # Convert special characters like < > & " ' to safe HTML Entities
            return html.escape(value.strip())
        return value


class EditAiServer(BaseModel):
    id: int = Field(gt=0, examples=[1])
    name: str = Field(min_length=2, max_length=100, examples=["Local vLLM Server"])
    provider_type: str = Field(
        max_length=50,
        examples=["openai_compatible"],
    )
    base_url: str = Field(
        min_length=10,
        examples=["http://192.168.1.50:8000/v1"],
    )
    is_active: bool = Field(default=True)
    timeout_seconds: int = Field(gt=0, examples=[60])
    priority: int = Field(ge=0, examples=[1])
    # Raising the protection is allowed for any caller with the route's
    # permission; lowering it needs the system account.
    is_protected: bool | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            # Convert special characters like < > & " ' to safe HTML Entities
            return html.escape(value.strip())
        return value


class EditAiServerApiKey(BaseModel):
    """Schema for updating only the provider API key of an AI server."""

    id: int = Field(gt=0, examples=[1])
    api_key: str = Field(
        min_length=10, max_length=255, examples=["sk-1234567890abcdef"]
    )

    model_config = ConfigDict(extra="forbid")

    @field_validator("api_key", mode="before")
    @classmethod
    def validate_api_key(cls, value: str) -> str:
        """Reject masked or malformed keys before they can reach the database."""
        cleaned = value.strip() if isinstance(value, str) else value
        if not cleaned or "*" in cleaned or len(cleaned) < 10:
            raise ValueError("Invalid API key format.")
        return cleaned


class PaginationAiServer(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[AiServer] = []


class ResponseAiServer(BaseModel):
    status: int
    message: str
    data: AiServer | list[AiServer] | PaginationAiServer | AiServerWithModels | int | None = None



@router.get("/", response_model=ResponseAiServer)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="limit data"),
    ] = 10,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_server_view")),
    ] = None,
) -> ResponseAiServer:
    limit = int(limit)
    # --- Redis cache lookup (list of AI servers) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            cached_data = json.loads(cached)
            return ResponseAiServer(
                status=200,
                message="success",
                data=PaginationAiServer(
                    limit=10,
                    items=cached_data["items"],
                    total_count=cached_data["total_count"],
                    total_pages=cached_data["total_pages"],
                    page=cached_data["page"],
                ),
            )
    except Exception:
        pass  # graceful degradation: Redis failure never stops the endpoint
    # --- End cache lookup ---

    offset = (page - 1) * limit
    count_query = select(func.count()).select_from(table_ai_server)
    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one()

    total_pages = (total_count + limit - 1) // limit  # ceil division
    data_query = select(table_ai_server).limit(limit).offset(offset)
    data_result = await db.execute(data_query)
    data = data_result.scalars().all()
    response = ResponseAiServer(
        status=200,
        message="success",
        data=PaginationAiServer(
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
            json.dumps(
                response.model_dump(mode="json"),
                default=str,
            ),
        )
    except Exception:
        pass
    # --- End store ---
    return response


@router.get("/{id}", response_model=ResponseAiServer)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_server_view")),
    ] = None,
) -> ResponseAiServer:
    # --- Redis cache lookup (single AI server) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        
        if cached is not None:
            return ResponseAiServer.model_validate(json.loads(cached))
        
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = (
        select(table_ai_server)
        .options(selectinload(table_ai_server.models))
        .where(table_ai_server.id == id)
    )
    
    result = await db.execute(query)
    data = result.unique().scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    response = ResponseAiServer(status=200, message="success", data=data)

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

@router.post("/", response_model=ResponseAiServer)
async def add(
    item: AddAiServer,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_server_create")),
    ] = None,
) -> ResponseAiServer:
    # Check for duplicate name? The model doesn't have a unique constraint on name, but we can if needed.
    # For now, we just insert.
    try:
        new_data = table_ai_server(
            name=item.name,
            provider_type=item.provider_type,
            base_url=item.base_url,
            api_key=item.api_key,
            is_active=item.is_active,
            timeout_seconds=item.timeout_seconds,
            priority=item.priority,
            is_protected=item.is_protected,
        )
        db.add(new_data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.SERVER_CREATED.value,
            target_resource="ai_servers",
            target_id=new_data.id,
            changes={
                "new": {
                    "name": new_data.name,
                    "provider_type": new_data.provider_type,
                    "base_url": new_data.base_url,
                    "is_active": new_data.is_active,
                    "timeout_seconds": new_data.timeout_seconds,
                    "priority": new_data.priority,
                }
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        await db.refresh(new_data)

        # --- Invalidate the AI servers cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:"
            )
        except Exception:
            pass
        # --- End invalidate ---

        # --- Invalidate the AI models cache: the model rows embed the server name ---
        await _invalidate_ai_models_caches()
        # --- End ai-models invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e
    return ResponseAiServer(
        data=new_data,
        status=200,
        message="Item added successfully.",
    )

@router.put("/", response_model=ResponseAiServer)
async def edit(
    item: EditAiServer,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_server_update")),
    ] = None,
) -> ResponseAiServer:
    query = select(table_ai_server).where(table_ai_server.id == item.id)
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if not existing_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"ID '{item.id}' not previously registered in the system.",
        )

    # Protected servers answer to the system account only.
    ensure_mutable(existing_data, user, action="update", incoming=item)

    # Update fields
    old_values = {
        "name": existing_data.name,
        "provider_type": existing_data.provider_type,
        "base_url": existing_data.base_url,
        "is_active": existing_data.is_active,
        "timeout_seconds": existing_data.timeout_seconds,
        "priority": existing_data.priority,
    }
    existing_data.name = item.name
    existing_data.provider_type = item.provider_type
    existing_data.base_url = item.base_url
    existing_data.is_active = item.is_active
    existing_data.timeout_seconds = item.timeout_seconds
    existing_data.priority = item.priority
    apply_protection_flag(existing_data, item)
    new_values = {
        "name": existing_data.name,
        "provider_type": existing_data.provider_type,
        "base_url": existing_data.base_url,
        "is_active": existing_data.is_active,
        "timeout_seconds": existing_data.timeout_seconds,
        "priority": existing_data.priority,
    }

    try:
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.SERVER_UPDATED.value,
            target_resource="ai_servers",
            target_id=existing_data.id,
            changes={"old": old_values, "new": new_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the AI servers cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:"
            )
        except Exception:
            pass
        # --- End invalidate ---

        # --- Invalidate the AI models cache: the model rows embed the server name ---
        await _invalidate_ai_models_caches()
        # --- End ai-models invalidate ---

        await db.refresh(existing_data)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e
    return ResponseAiServer(
        data=existing_data,
        status=200,
        message="Item updated successfully.",
    )


@router.patch("/", response_model=ResponseAiServer)
async def edit_api_key(
    item: EditAiServerApiKey,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_server_update")),
    ] = None,
) -> ResponseAiServer:
    """Update only the provider API key of an AI server.

    The key is a secret: it is validated here and never echoed back - the response
    model masks it before it leaves the service.
    """
    query = select(table_ai_server).where(table_ai_server.id == item.id)
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if not existing_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{item.id}' not previously registered in the system.",
        )

    # The provider key is part of the row: a protected server stays frozen.
    ensure_mutable(existing_data, user, action="update")

    existing_data.api_key = item.api_key
    try:
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.SERVER_UPDATED.value,
            target_resource="ai_servers",
            target_id=existing_data.id,
            # The key itself is a secret and is never logged; only the
            # fact that it changed is recorded.
            changes={"new": {"action": "provider_api_key_changed"}},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the AI servers cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:"
            )
        except Exception:
            pass
        # --- End invalidate ---

        # --- Invalidate the AI models cache: the model rows embed the server name ---
        await _invalidate_ai_models_caches()
        # --- End ai-models invalidate ---

        await db.refresh(existing_data)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e
    return ResponseAiServer(
        data=existing_data,
        status=200,
        message="Item updated successfully.",
    )


@router.delete("/{id}", response_model=ResponseAiServer)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="ai_server_delete")),
    ] = None,
) -> ResponseAiServer:
    query = select(table_ai_server).where(table_ai_server.id == id)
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
        "provider_type": data.provider_type,
        "base_url": data.base_url,
        "is_active": data.is_active,
        "timeout_seconds": data.timeout_seconds,
        "priority": data.priority,
    }
    try:
        await db.delete(data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.SERVER_DELETED.value,
            target_resource="ai_servers",
            target_id=data.id,
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the AI servers cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:"
            )
        except Exception:
            pass
        # --- End invalidate ---

        # --- Invalidate the AI models cache: model rows embed server name ---
        await _invalidate_ai_models_caches()
        # --- End ai-models invalidate ---

    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred during deletion process.",
        ) from e
    return ResponseAiServer(
        status=200,
        message=f"Item with ID '{id}' deleted successfully.",
        data=data.id,
    )