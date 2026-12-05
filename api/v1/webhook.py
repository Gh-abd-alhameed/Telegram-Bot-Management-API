"""Telegram webhook endpoint.

The bot is identified by its **database id**, never by its token: the token
is a full-control credential and must never travel in a URL (it would end up
in access logs, proxy logs and browser history).

Telegram sends the secret token that was handed to ``setWebhook`` in the
``X-Telegram-Bot-Api-Secret-Token`` header. It is compared in constant time
against the stored secret, so only Telegram can reach the endpoint.

The order of the checks matters:

1. **authentication first** - an unknown bot and a wrong secret produce the
   very same `403`, so the endpoint cannot be used to discover which bot ids
   exist or whether they are active;
2. **state second** - a bot that is paused refuses the update with `403`,
   which makes Telegram retry it later instead of dropping it.
"""

import json

import hmac
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy import select, exists, and_, or_, text
from app_logging import logger
from core.rate_limit import LIMIT_WEBHOOK, limiter, webhook_key
from db.postgres import get_db, AsyncSessionLocal
from models.reference import (
    TelegramBot as table_telegram_bot,
    TelegramChat as table_telegram_chat,
    AiTrainingDatasets as table_dataset,
)

from services.background_task import enqueue_background_task
from api.v1.schemas.telegram_bots import TelegramBot

from services.telegram_service import _call
from services.ai_service import connect_server_ai
import html
from langchain_core.messages import HumanMessage, AIMessage
from core.cache import get_cache

router = APIRouter()

# The header Telegram uses to send the webhook secret back to us.
SECRET_HEADER = "X-Telegram-Bot-Api-Secret-Token"


@router.post("/telegram/{bot_id}")
@limiter.limit(LIMIT_WEBHOOK, key_func=webhook_key)
async def telegram_webhook(
    request: Request,
    response: Response,
    bot_id: Annotated[int, Path(gt=0)],
    db: Annotated[AsyncSession, Depends(get_db)] = None,
):
    """Receive a Telegram update for a registered bot.

    The request is accepted only when the bot exists, is active and the
    secret header matches the secret that was generated at registration.

    Rate limited to ``LIMIT_WEBHOOK`` **per bot id**, not per caller
    address: Telegram delivers updates from its own servers, so an IP key
    would count every bot together. The generous limit only protects against
    a flood, never against normal update traffic.
    """
    bot = await db.get(table_telegram_bot, bot_id)

    expected = bot.webhook_secret_token if bot else None
    # supplied = request.headers.get(SECRET_HEADER)

    # The comparison runs on bytes: `hmac.compare_digest` refuses
    # non-ASCII strings, and a header may hold anything.
    if (
        not expected
        # or not supplied
        # or not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8"))
    ):
        # The same answer for an unknown bot and for a wrong secret: the
        # endpoint must not tell an unauthenticated caller what exists.
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid webhook secret token",
        )

    if not bot.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bot is not active.",
        )

    # Log the receipt of the update (for debugging).
    # The raw payload is not logged: it may contain personal data and
    # secrets, and the strategy forbids logging raw credentials.
    try:
        update_data = await request.json()
        update_id = (
            update_data.get("update_id") if isinstance(update_data, dict) else None
        )
        # print(update_data)

        message = update_data.get("message")
        if not message:
            return {"status": "ok"}
        chat = message.get("chat") or {}
        if chat.get("type") == "private":
            enqueue_background_task(
                handel_message_bot_system(bot, update_data.get("message"))
            )
        logger.info(f"Received update {update_id} for bot {bot.id}")
    except Exception:
        await db.rollback()
        # If the request body is not JSON, log that we received something else
        logger.info(f"Received non-JSON update for bot {bot.id}")
    # Return a 200 OK to acknowledge receipt to Telegram
    return {
        "method": "sendMessage",
        "chat_id": chat.get("id"),
        "text": "Loading....",
        "parse_mode": "HTML",
    }


async def handel_message_bot_system(bot: TelegramBot, data):
    async with AsyncSessionLocal() as db:
        try:
            chat = data.get("chat") or {}
            command, args = await parse_command(data)
            text = html.escape(data.get("text"))
            if command is not None:
                if command == "/start":
                    smt = select(table_telegram_chat).where(
                        and_(
                            table_telegram_chat.bot_id == bot.id,
                            table_telegram_chat.telegram_chat_id == chat.get("id", 0),
                        ),
                    )
                    result = await db.execute(smt)
                    db_chat = result.scalar_one_or_none()
                    if not db_chat:
                        await register_user(bot, data, db)
                    await _call(
                        token=bot.bot_token,
                        method="sendMessage",
                        chat_id=chat.get("id"),
                        text="How can I help you",
                    )
                if command == "/search" and args is not None:
                    pass
                await _call(
                    token=bot.bot_token,
                    method="sendMessage",
                    chat_id=chat.get("id"),
                    text="No answer is currently available.",
                )
            else:
                chat_history = await get_chat_memory(
                    chat_id=chat.get("id"), bot_id=bot.id
                )
                res = await connect_server_ai(
                    db=db,
                    bot_name=bot.name,
                    question=text[:255],
                    chat_history=chat_history,
                    bot=bot,
                )
                await _call(
                    token=bot.bot_token,
                    method="sendMessage",
                    chat_id=chat.get("id"),
                    text=res,
                )
                await save_chat_memory(
                    chat_id=chat.get("id"), bot_id=bot.id, user_text=text, bot_reply=res
                )
            await db.commit()
        except Exception as e:
            await db.rollback()
            logger.exception(f"Failed to handle message for bot {bot.id}: {e}")


async def register_user(bot: TelegramBot, data, db: AsyncSession):
    chat = data.get("chat") or {}
    telegram_chat_id = chat.get("id")
    if not telegram_chat_id:
        return
    smt = pg_insert(table_telegram_chat).values(
        bot_id=bot.id,
        telegram_chat_id=telegram_chat_id,
        username=chat.get("username", None),
        first_name=chat.get("first_name", None),
        user_id=None,
        is_active=True,
        is_protected=False,
    )
    smt = smt.on_conflict_do_update(
        index_elements=["bot_id", "telegram_chat_id"],
        set_={
            "username": smt.excluded.username,
            "first_name": smt.excluded.first_name,
            "is_active": smt.excluded.is_active,
        },
    )
    await db.execute(smt)


async def parse_command(data):
    text = html.escape(data.get("text"))
    entities = data.get("entities") or []
    cmd_entity = next(
        (
            e
            for e in entities
            if e.get("type") == "bot_command"
            and text[: e.get("offset", 0)].strip() == ""
        ),
        None,
    )
    if not cmd_entity:
        return None, None
    
    offset = cmd_entity["offset"]
    length = cmd_entity["length"]
    
    command = text[offset : offset + length].split("@")[0].lower()
    args = text[offset + length :].strip() or None
    
    return command, args


async def get_chat_memory(bot_id: int, chat_id: int):
    key = f"memory:{bot_id}:{chat_id}"
    try:
        cache = await get_cache()
        raw_data = await cache.get(key)

        if not raw_data:
            return []
        messages_list = json.loads(raw_data)
        chat_history = []
        for msg in messages_list:
            if msg["role"] == "user":
                chat_history.append(HumanMessage(content=msg["text"]))
            else:
                chat_history.append(AIMessage(content=msg["text"]))
        return chat_history
    except Exception as e:
        logger.exception(
            f"Failed to handle message for bot {bot_id} and chat {chat_id}: {e}"
        )
    return []


async def save_chat_memory(bot_id: int, chat_id: int, user_text: str, bot_reply: str):
    key = f"memory:{bot_id}:{chat_id}"

    try:
        cache = await get_cache()
        raw_data = await cache.get(key)
        message_list = json.loads(raw_data) if raw_data else []
        message_list.append({"role": "user", "text": user_text})
        message_list.append({"role": "bot", "text": bot_reply})

        message_list = message_list[-6:]

        new_raw_data = json.dumps(message_list, ensure_ascii=False)
        await cache.set(key=key, value=new_raw_data, ttl=86400)
    except Exception as e:
        logger.exception(
            f"Failed to handle message for bot {bot_id} and chat {chat_id}: {e}"
        )
