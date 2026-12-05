"""The Telegram bots of the end user.

A user may register a bot of their own. The bot type is not chosen by the
client: a bot that is registered here is always a ``user`` bot, and the
owner is always the authenticated account. The dashboard registers system
bots; the two kinds never mix.

The bot token is verified against Telegram before anything is stored, and
the webhook is registered with Telegram at the same moment, so the system
never holds a bot that Telegram does not know about. The token itself
never travels back to a client: it is a credential that grants full
control over the bot.
"""

import math
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from api.v1.schemas.telegram_bots import (
    AddTelegramBot,
    EditTelegramBot,
    PaginationTelegramBots,
    ResponseTelegramBot,
    TelegramBot,
    WebhookStatus,
)
from core.enums import AuditAction, TelegramBotType
from db.postgres import get_db
from models.reference import (
    Department as table_department,
    TelegramBot as table_telegram_bot,
    ApiKey as table_api_key,
)
from services import telegram_service
from services.api_key_service import is_key_expired
from services.audit_service import _audit
from services.protection import ensure_mutable
from services.unified_authorization import require_unified_permission
from core.cache import get_cache
from core.rate_limit import LIMIT_WEBHOOK_STATUS, limiter
import json


router = APIRouter()

# Cache key families for this resource. Every key carries the owner's id:
# the panel serves one user's bots only. The admin telegram-bots families
# embed the same bots, so the write paths invalidate both sides. The
# webhook-status route is deliberately NOT cached: it reports the live
# state Telegram holds right now.
CACHE_LIST_PREFIX = "list:user:telegram-bots"
CACHE_ITEM_PREFIX = "item:user:telegram-bots"
CACHE_ADMIN_LIST_PREFIX = "list:admin:telegram-bots"
CACHE_ADMIN_ITEM_PREFIX = "item:admin:telegram-bots"


async def _invalidate_bot_caches(user_id: int) -> None:
    """Invalidate the user's bot caches, the admin bots cache and the
    dashboard aggregates (approved rule: every write invalidates its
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


def _bot_query(user_id: int):
    """The query that loads the bots of one user."""
    return (
        select(table_telegram_bot)
        .options(
            joinedload(table_telegram_bot.user),
            joinedload(table_telegram_bot.api_key),
            joinedload(table_telegram_bot.department),
        )
        .where(table_telegram_bot.user_id == user_id)
    )


async def _own_bot(db: AsyncSession, user_id: int, bot_id: int):
    """Return one of the bots of the user, or answer 404."""
    result = await db.execute(
        _bot_query(user_id).where(table_telegram_bot.id == bot_id)
    )
    bot = result.unique().scalar_one_or_none()
    if bot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Telegram Bot with ID '{bot_id}' not found.",
        )
    return bot


@router.get("/", response_model=ResponseTelegramBot)
async def get_bots(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="telegram_bot_view")),
    ] = None,
) -> ResponseTelegramBot:
    """List the Telegram bots of the authenticated account."""
    limit = 10

    # --- Redis cache lookup (this user's paginated bots) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{current_user.id}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseTelegramBot.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    offset = (page - 1) * limit

    result = await db.execute(
        _bot_query(current_user.id).limit(limit).offset(offset)
    )
    data = result.unique().scalars().all()

    count_query = select(func.count()).select_from(table_telegram_bot).where(
        table_telegram_bot.user_id == current_user.id
    )
    total_count = (await db.execute(count_query)).scalar_one()
    total_pages = math.ceil(total_count / limit)

    response = ResponseTelegramBot(
        status=200,
        message="success",
        data=PaginationTelegramBots(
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


@router.get("/{id}", response_model=ResponseTelegramBot)
async def get_bot_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="telegram_bot_view")),
    ] = None,
) -> ResponseTelegramBot:
    """Return one of the Telegram bots of the authenticated account."""
    # --- Redis cache lookup (single bot of this user) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{current_user.id}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseTelegramBot.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    data = await _own_bot(db, current_user.id, id)
    response = ResponseTelegramBot(status=200, message="success", data=data)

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


@router.get("/{id}/webhook-status", response_model=ResponseTelegramBot)
@limiter.limit(LIMIT_WEBHOOK_STATUS)
async def get_webhook_status(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    request: Request,
    response: Response,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="telegram_bot_view")),
    ] = None,
) -> ResponseTelegramBot:
    """Report the webhook registration Telegram holds for a bot.

    Rate limited to ``LIMIT_WEBHOOK_STATUS`` per authenticated principal:
    every call reaches the Telegram API, so it is bounded.
    """
    bot = await _own_bot(db, current_user.id, id)

    try:
        info = await telegram_service.get_webhook_info(bot.bot_token)
    except telegram_service.TelegramAuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Telegram rejected this bot token.",
        ) from exc
    except telegram_service.TelegramError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach the Telegram API. Try again later.",
        ) from exc

    return ResponseTelegramBot(
        status=200,
        message="success",
        data=WebhookStatus(
            url=info.get("url"),
            pending_update_count=int(info.get("pending_update_count") or 0),
            last_error_message=info.get("last_error_message"),
            last_error_date=info.get("last_error_date"),
            allowed_updates=list(info.get("allowed_updates") or []),
            has_custom_certificate=bool(info.get("has_custom_certificate")),
        ),
    )


@router.post("/", response_model=ResponseTelegramBot)
async def add(
    item: AddTelegramBot,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="telegram_bot_create")),
    ] = None,
) -> ResponseTelegramBot:
    """Register a bot that belongs to the authenticated account.

    The bot type is fixed to ``user`` and the owner is the authenticated
    account: neither is accepted from the client.
    """
    if item.department_id:
        if not await db.get(table_department, item.department_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Department not found"
            )

    # Protection is raised from the dashboard only; the end-user panel
    # must not be able to freeze its own rows.
    if "is_protected" in item.model_fields_set:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="'is_protected' is managed by the dashboard.",
        )

    api_key_id = None
    if item.api_key_id:
        # Validate that the API key belongs to the user, is active, and not expired
        result = await db.execute(
            select(table_api_key).where(
                table_api_key.id == item.api_key_id,
                table_api_key.user_id == current_user.id
            )
        )
        api_key = result.scalar_one_or_none()
        if not api_key:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="API Key not found"
            )
        if not api_key.is_active or is_key_expired(api_key):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="API Key is not active or has expired"
            )
        api_key_id = api_key.id

    # A duplicate is rejected before Telegram is contacted: the second
    # registration would only re-point the webhook of the first one.
    existing = await db.scalar(
        select(table_telegram_bot.id).where(
            table_telegram_bot.bot_token == item.bot_token
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This bot token is already registered in the system.",
        )

    try:
        new_bot = await telegram_service.register_bot(
            db,
            name=item.name,
            bot_token=item.bot_token,
            bot_type=TelegramBotType.USER,
            user_id=current_user.id,
            admin_id=None,
            api_key_id=api_key_id,
            department_id=current_user.department_id,
            is_active=item.is_active,
        )
    except telegram_service.TelegramAuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Telegram rejected this bot token.",
        ) from exc
    except telegram_service.TelegramUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach the Telegram API. Try again later.",
        ) from exc
    except telegram_service.TelegramError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Telegram refused to register the webhook.",
        ) from exc
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This bot token is already registered in the system.",
        ) from exc
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from exc

    # Reload with relationships for the response.
    result = await db.execute(
        _bot_query(current_user.id).where(table_telegram_bot.id == new_bot.id)
    )
    data = result.unique().scalar_one()

    # The bot token is a credential and is never logged; only the
    # server-computed metadata is recorded.
    await _audit(
        db,
        actor_type="user",
        actor_id=current_user.id,
        action=AuditAction.TELEGRAM_BOT_CREATED.value,
        target_resource="telegram_bots",
        target_id=new_bot.id,
        changes={"new": {
            "name": new_bot.name,
            "bot_username": new_bot.bot_username,
            "bot_type": new_bot.bot_type,
            "api_key_id": new_bot.api_key_id,
            "department_id": new_bot.department_id,
        }},
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        status_code=201,
    )
    await db.commit()

    # --- Invalidate the bot caches (this user + admin) + dashboard ---
    await _invalidate_bot_caches(current_user.id)
    # --- End invalidate ---

    return ResponseTelegramBot(
        status=201,
        message="Telegram Bot created successfully.",
        data=data,
    )


@router.patch("/", response_model=ResponseTelegramBot)
async def edit(
    item: EditTelegramBot,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="telegram_bot_update")),
    ] = None,
) -> ResponseTelegramBot:
    """Rename a bot of the account or pause/resume it.

    Nothing else can be changed: a registered bot is bound to Telegram.
    """
    existing_bot = await _own_bot(db, current_user.id, item.id)

    # A protected bot answers to the system account only, even to its
    # owner.
    ensure_mutable(existing_bot, current_user, action="update", incoming=item)
    if "is_protected" in item.model_fields_set:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="'is_protected' is managed by the dashboard.",
        )

    old_values = {
        "name": existing_bot.name,
        "is_active": existing_bot.is_active,
    }

    try:
        if item.name is not None:
            existing_bot.name = item.name
        if item.is_active is not None:
            existing_bot.is_active = item.is_active
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=current_user.id,
            action=AuditAction.TELEGRAM_BOT_UPDATED.value,
            target_resource="telegram_bots",
            target_id=existing_bot.id,
            # The bot token and the webhook secret are secrets and are
            # never logged; only the mutable fields are recorded.
            changes={"old": old_values, "new": {
                "name": existing_bot.name,
                "is_active": existing_bot.is_active,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while updating data.",
        ) from exc

    # --- Invalidate the bot caches (this user + admin) + dashboard ---
    await _invalidate_bot_caches(current_user.id)
    # --- End invalidate ---

    # Reload with relationships for the response.
    result = await db.execute(
        _bot_query(current_user.id).where(table_telegram_bot.id == existing_bot.id)
    )
    data = result.unique().scalar_one()

    return ResponseTelegramBot(
        status=200,
        message="Telegram Bot updated successfully.",
        data=data,
    )


@router.delete("/{id}", response_model=ResponseTelegramBot)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="telegram_bot_delete")),
    ] = None,
) -> ResponseTelegramBot:
    """Delete a bot of the account and stop Telegram from posting to it."""
    bot = await _own_bot(db, current_user.id, id)

    ensure_mutable(bot, current_user, action="delete")

    old_values = {
        "name": bot.name,
        "bot_username": bot.bot_username,
        "bot_type": bot.bot_type,
        "is_active": bot.is_active,
    }

    # The database is the source of truth, so the row goes first. The
    # webhook URL is derived from the bot id, so once the row is gone the
    # endpoint refuses every call and a leftover registration at Telegram
    # is harmless.
    try:
        await db.delete(bot)
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=current_user.id,
            action=AuditAction.TELEGRAM_BOT_DELETED.value,
            target_resource="telegram_bots",
            target_id=bot.id,
            # The bot token and the webhook secret are secrets and are
            # never logged.
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while deleting Telegram Bot.",
        ) from exc

    # --- Invalidate the bot caches (this user + admin) + dashboard ---
    await _invalidate_bot_caches(current_user.id)
    # --- End invalidate ---

    # Best effort: if Telegram is unreachable the bot is still deleted.
    await telegram_service.unregister_bot(bot)

    return ResponseTelegramBot(
        status=200,
        message="Telegram Bot deleted successfully.",
        data=id,
    )
