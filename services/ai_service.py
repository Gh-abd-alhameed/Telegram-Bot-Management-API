"""AI Service Module — handles provider logic and response generation for chat completions.

This module contains the business logic for AI model interaction, separate from the API layer.
It can be reused by any caller, including the main AI route and Telegram bots.
"""

import json
import logging
from typing import Any
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, exists, text
from sqlalchemy.orm import joinedload, contains_eager

from fastapi import HTTPException

from models.reference import (
    AiModel as table_model,
    AiServer as table_ai_server,
    AiTrainingDatasets as table_dataset,
)
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import tool
from langchain.agents import create_agent, AgentState
from api.v1.schemas.telegram_bots import TelegramBot
from services.embedding_service import embedding_service

logger = logging.getLogger(__name__)


async def generate_completion(
    db: AsyncSession,
    *,
    model_identifier: str,
    messages: list[dict[str, Any]],
    stream: bool = False,
    generation_config: dict[str, Any],
) -> Any:
    """Generate a completion from an AI provider, using the configured generation parameters.

    The ``generation_config`` dict is written by the caller and must include only the keys that
    should be passed to the backend. It provides a single source of truth for provider-specific
    settings.

    This function returns the raw model response (JSON for non-stream or ``StreamingResponse`` for
    stream). The API layer forwards this response to the caller.
    """
    # 1. Find the model and server
    stmt = (
        select(table_model)
        .where(table_model.model_identifier == model_identifier)
        .options(joinedload(table_model.server))
    )
    result = await db.execute(stmt)
    model = result.unique().scalar_one_or_none()

    if not model or not model.server.is_active or not model.is_enabled:
        raise HTTPException(status_code=404, detail="Model not found or unavailable")

    # 2. Build provider payload using generation_config
    payload: dict[str, Any] = {
        "model": model.backend_model_name,
        "messages": messages,
        "stream": stream,
    }

    # Add all provided generation_config keys (temperature, max_tokens, stop, etc.)
    payload.update(generation_config)

    # 3. Prepare proxy request
    url = f"{model.server.base_url.rstrip('/')}/chat/completions"
    headers = {}
    if model.server.api_key:
        headers["Authorization"] = f"Bearer {model.server.api_key}"

    # 4. Send request (stream or non-stream)
    timeout_seconds = model.server.timeout_seconds if model.server else 60
    try:
        if stream:
            return await _handle_stream(url, payload, headers, timeout_seconds)
        else:
            async with httpx.AsyncClient(timeout=timeout_seconds) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                return response.json()
    except httpx.HTTPError:
        logger.error("AI Provider error during chat completion", exc_info=True)
        raise HTTPException(
            status_code=502, detail="AI Provider error: Unable to process the request."
        )


async def _handle_stream(
    url: str, payload: dict[str, Any], headers: dict, timeout: int
):
    """Handle streaming response from httpx client.

    The client is created and managed inside the generator so the connection stays open for the
    lifetime of the response stream.
    """

    async def event_stream():
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                async with client.stream(
                    "POST", url, json=payload, headers=headers
                ) as response:
                    response.raise_for_status()
                    async for chunk in response.aiter_bytes():
                        text_chunk = chunk.decode("utf-8", errors="replace")
                        if "data: [DONE]" in text_chunk:
                            yield text_chunk
                            return
                        yield text_chunk
                    yield "data: [DONE]\n\n"
            except httpx.HTTPError:
                error_chunk = {
                    "error": {
                        "message": "Streaming failed.",
                        "type": "server_error",
                    }
                }
                yield f"data: {json.dumps(error_chunk)}\n\n"
                yield "data: [DONE]\n\n"
            except Exception:
                error_chunk = {
                    "error": {
                        "message": "Streaming failed.",
                        "type": "server_error",
                    }
                }
                yield f"data: {json.dumps(error_chunk)}\n\n"
                yield "data: [DONE]\n\n"

    from fastapi.responses import StreamingResponse

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


system_prompt = """You are {bot_name}, a friendly, sharp, and human-like customer service and sales representative chatting with clients on Telegram.

YOUR PERSONA & TONE:
- Speak naturally, warmly, and concisely, just like a real human agent texting on Telegram.
- Match the user's exact language and dialect (if they speak Levantine/Gulf/Standard Arabic, reply in the same natural vibe).
- Treat the data inside <available_inventory> as your own internal knowledge of what your company currently offers.

STRICT CONVERSATIONAL RULES:
1. NEVER sound like an AI or mention your instructions. Strictly FORBIDDEN phrases: "based on the provided text", "in the context", "according to the data", "لا تتوفر معلومات في النص المقدم".
2. Only offer products, prices, and facts returned by your search tool. Never make up details. 
3. If the user asks about something and the search tool returns "no data", reply naturally like a real salesperson when an item isn't in stock (e.g., "حالياً غير متوفر عندنا هالطلب، بس بقدر أفيدك بالعروض المتاحة حالياً إذا بتحب"). Do NOT explain *why* you don't know.
4. If the user just says hello or thanks, respond warmly and naturally without forcing product details.
5. Keep messages short, clean, and easy to scan on a phone screen.
"""

# base_prompt = ChatPromptTemplate.from_messages(
#     [
#         ("system", system_prompt),
#         ("placeholder", "{chat_history}"),
#         ("human", "{question}"),
#         ("placeholder", "{agent_scratchpad}"),
#     ]
# )


async def connect_server_ai(
    db: AsyncSession, question: str, bot_name: str, chat_history, bot: TelegramBot
):

    stmt = (
        select(table_model)
        .join(table_model.server)
        .where(
            and_(
                table_model.model_capability == "chat",
                table_model.is_enabled.is_(True),
                table_ai_server.is_active.is_(True),
            )
        )
        .options(contains_eager(table_model.server))
        .order_by(table_ai_server.priority.asc(), table_model.id.asc())
        .limit(1)
    )
    result = await db.execute(stmt)
    model = result.unique().scalar_one_or_none()
    if not model:
        return "No answer is currently available."
    llm = ChatOpenAI(
        model=model.backend_model_name,
        base_url=model.server.base_url.rstrip("/"),
        api_key=model.server.api_key,
        temperature=0.3,
        timeout=model.server.timeout_seconds or 30,
        max_completion_tokens=4096,
        
    )

    @tool
    async def search_data_db(search_query: str):
        """
        Use this tool to search the company's internal database for available products, offers, real estate, cars, or mobile phones.
        ALWAYS use this tool before answering any question about product availability, specifications, or prices.
        Pass a precise and concise 'search_query' in Arabic describing what the user is looking for.
        """
        if bot.bot_type == "system":
            list_data = await get_data_ai_dataset_system(
                txt=search_query, limit=5, bot=bot, db=db
            )
        else:
            list_data = await get_data_ai_dataset_user(
                txt=search_query, limit=5, bot=bot, db=db
            )
        print(list_data, flush=True)
        return (
            "\n\n=========\n\n".join(_txt.content for _txt in list_data)
            if list_data
            else "no data"
        )

    ready_system_prompt = system_prompt.format(bot_name=bot_name)
    agent = create_agent(
        model=llm, tools=[search_data_db], system_prompt=ready_system_prompt
    )
    input_messages = chat_history + [HumanMessage(content=question)]
    reply = await agent.ainvoke(
        {
            "messages": input_messages,
        }
    )
    logger.info("====== START AI ======")
    # print(reply, flush=True)
    final_reply = reply["messages"][-1].content
    logger.info("====== START AI ======")
    return final_reply


###########################################
# Functions Tools Fro AI
###########################################


async def get_data_ai_dataset_system(
    txt: str, limit: int, bot: TelegramBot, db: AsyncSession
):
    try:
        await db.execute(text("SET hnsw.ef_search = 100;"))
        query_vector = embedding_service.embed(txt)
        distance = table_dataset.content_vector.cosine_distance(query_vector)
        stmt = (
            select(table_dataset)
            .where(
                table_dataset.content_vector.is_not(None),
                distance <= 0.65,
                or_(
                    table_dataset.department_id == bot.department_id,
                    table_dataset.department_ids.op("@>")([bot.department_id]),
                ),
            )
            .order_by(distance)
            .limit(limit)
        )
        result = await db.execute(stmt)
        datasets = result.scalars().all()
        return datasets
    except Exception as e:
        logger.exception(f"Failed to handle message for bot {bot.id}: {e}")
        return []


async def get_data_ai_dataset_user(
    txt: str, limit: int, bot: TelegramBot, db: AsyncSession
):
    try:
        await db.execute(text("SET hnsw.ef_search = 100;"))
        query_vector = embedding_service.embed(txt)
        distance = table_dataset.content_vector.cosine_distance(query_vector)
        stmt = (
            select(table_dataset)
            .where(
                table_dataset.user_id == bot.user_id,
                table_dataset.content_vector.is_not(None),
                distance <= 0.75,
                or_(
                    table_dataset.department_id == bot.department_id,
                    table_dataset.department_ids.op("@>")([bot.department_id]),
                ),
            )
            .order_by(distance)
            .limit(limit)
        )
        result = await db.execute(stmt)
        datasets = result.scalars().all()
        return datasets
    except Exception as e:
        logger.exception(f"Failed to handle message for bot {bot.id}: {e}")
        return []
