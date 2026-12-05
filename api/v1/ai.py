from typing import Annotated, Any
import logging
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import text, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from core.rate_limit import LIMIT_AI_CHAT, LIMIT_SEARCH, limiter

logger = logging.getLogger(__name__)

from db.postgres import get_db
from models.reference import (
    AiTrainingDatasets as table_dataset,
    AiModel as table_model,
    AiServer as table_server,
)
from services.ai_service import generate_completion
from services.embedding_service import embedding_service
from services.unified_authorization import require_unified_permission
from api.v1.schemas.ai import (
    SearchResponse,
    SearchResult,
    ChatRequest,
    ModelInfo,
)

router = APIRouter()

# --- Search Routes ---
@router.get("/search", response_model=SearchResponse)
@limiter.limit(LIMIT_SEARCH)
async def semantic_search(
    db: Annotated[AsyncSession, Depends(get_db)],
    q: Annotated[str, Query(min_length=1)],
    request: Request,
    response: Response,
    limit: Annotated[int, Query(ge=1, le=10)] = 5,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="dataset_view")),
    ] = None,
) -> SearchResponse:
    """Semantic search in datasets.

    Rate limited to ``LIMIT_SEARCH`` per authenticated principal (the
    embedding computation is the expensive part, not the IP).
    """
    # 1. Set search parameters for accuracy
    await db.execute(text("SET hnsw.ef_search = 100;"))

    # 2. Embed query
    query_vector = embedding_service.embed(q)

    # 3. Perform vector search
    # Using pgvector operator <=> for cosine distance
    stmt = (
        select(table_dataset)
        .where(table_dataset.user_id == current_user.id)
        .order_by(table_dataset.content_vector.cosine_distance(query_vector))
        .limit(limit)
    )
    result = await db.execute(stmt)
    datasets = result.scalars().all()

    results = [
        SearchResult(
            id=d.id,
            title=d.title,
            data_source_type=d.data_source_type,
            content=d.content,
        ) for d in datasets
    ]

    return SearchResponse(data=results)

# --- AI Model Routes ---
@router.get("/models", response_model=list[ModelInfo])
@limiter.limit(LIMIT_SEARCH)
async def list_models(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    response: Response,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="ai_chat_access")),
    ] = None,
):
    """List enabled AI models.

    Rate limited to ``LIMIT_SEARCH`` per authenticated principal.
    """
    stmt = select(table_model).where(table_model.is_enabled == True).options(joinedload(table_model.server))
    result = await db.execute(stmt)
    models = result.scalars().all()

    return [
        ModelInfo(
            id=m.id,
            model_identifier=m.model_identifier,
            backend_model_name=m.backend_model_name,
            provider_type=m.server.provider_type,
            is_enabled=m.is_enabled,
            owned_by=m.owned_by,
        ) for m in models
    ]

# --- Chat Proxy Route ---
@router.post("/chat/completions")
@limiter.limit(LIMIT_AI_CHAT)
async def chat_completion(
    item: ChatRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    response: Response,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="ai_chat_access")),
    ] = None,
):
    """Proxy chat completion to the backend server (OpenAI-compatible).

    Rate limited to ``LIMIT_AI_CHAT`` per authenticated principal: every call
    reaches the external model server, so it is the most expensive route in
    the application. The limit is checked before the proxy call starts, and
    also before an SSE stream begins.
    """
    messages = [{"role": m.role, "content": m.content} for m in item.messages]

    # The request carries the OpenAI-compatible generation settings; the
    # service writes the actual payload from this dict.
    generation_config: dict[str, Any] = {
        "temperature": item.temperature,
        "top_p": item.top_p,
        "presence_penalty": item.presence_penalty,
        "frequency_penalty": item.frequency_penalty,
    }

    return await generate_completion(
        db=db,
        model_identifier=item.model,
        messages=messages,
        stream=item.stream,
        generation_config=generation_config,
    )