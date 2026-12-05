from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    status,
    Query,
    Path,
    Body,
)
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload
from models.reference import (
    TelegramChat as table_telegram_chat,
    Admin as SQLAlchemyAdmin,
)
from api.v1.schemas.telegram_chats import (
    EditTelegramChat,
    ResponseTelegramChat,
)
from db.postgres import get_db
from typing import Annotated, Literal
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import apply_protection_flag, ensure_mutable
import math
from datetime import datetime
from core.cache import get_cache
import json

router = APIRouter()

# Cache key families for this resource. Telegram chat rows feed the
# dashboard KPIs, so every write also invalidates the dashboard aggregates.
CACHE_LIST_PREFIX = "list:admin:telegram-chats"
CACHE_ITEM_PREFIX = "item:admin:telegram-chats"

# --- Schemas ---


class BotNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    bot_username: str | None


class UserNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    username: str


class TelegramChat(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    bot_id: int
    telegram_chat_id: int
    username: str | None
    first_name: str | None
    user_id: int | None
    is_active: bool
    created_at: datetime
    is_protected: bool = False

    bot: BotNested | None = None
    user: UserNested | None = None


class PaginationTelegramChats(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[TelegramChat] = []


class ResponseTelegramChat(BaseModel):
    status: int
    message: str
    data: TelegramChat | list[TelegramChat] | PaginationTelegramChats | int | None = (
        None
    )


# --- Routes ---


@router.get("/", response_model=ResponseTelegramChat)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="limit data"),
    ] = 10,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="telegram_chat_view")),
    ] = None,
) -> ResponseTelegramChat:
    limit = int(limit)

    # --- Redis cache lookup (paginated telegram chats) ---
    # cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    # try:
    #     cache = await get_cache()
    #     cached = await cache.get(cache_key)
    #     if cached is not None:
    #         return ResponseTelegramChat.model_validate(json.loads(cached))
    # except Exception:
    #     pass
    # --- End cache lookup ---

    offset = (page - 1) * limit

    data_query = (
        select(table_telegram_chat)
        .options(
            joinedload(table_telegram_chat.bot), joinedload(table_telegram_chat.user)
        )
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(data_query)
    data = result.unique().scalars().all()

    count_query = select(func.count()).select_from(table_telegram_chat)
    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one()
    total_pages = math.ceil(total_count / limit)

    response = ResponseTelegramChat(
        status=200,
        message="success",
        data=PaginationTelegramChats(
            total_count=total_count,
            page=page,
            limit=limit,
            total_pages=total_pages,
            items=data,
        ),
    )

    # --- Store in Redis ---
    # try:
    #     cache = await get_cache()
    #     await cache.set(
    #         cache_key,
    #         json.dumps(response.model_dump(mode="json")),
    #     )
    # except Exception:
    #     pass
    # --- End store ---
    return response


@router.get("/{id}", response_model=ResponseTelegramChat)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="telegram_chat_view")),
    ] = None,
) -> ResponseTelegramChat:
    # --- Redis cache lookup (single telegram chat) ---
    # cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    # try:
    #     cache = await get_cache()
    #     cached = await cache.get(cache_key)
    #     if cached is not None:
    #         return ResponseTelegramChat.model_validate(json.loads(cached))
    # except Exception:
    #     pass  # graceful degradation
    # --- End cache lookup ---

    query = (
        select(table_telegram_chat)
        .options(
            joinedload(table_telegram_chat.bot), joinedload(table_telegram_chat.user)
        )
        .where(table_telegram_chat.id == id)
    )
    result = await db.execute(query)
    data = result.unique().scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Telegram Chat with ID '{id}' not found.",
        )
    response = ResponseTelegramChat(status=200, message="success", data=data)

    # --- Store in Redis ---
    # try:
    #     cache = await get_cache()
    #     await cache.set(
    #         cache_key,
    #         json.dumps(response.model_dump(mode="json")),
    #     )
    # except Exception:
    #     pass
    # --- End store ---
    return response


@router.delete("/{id}", response_model=ResponseTelegramChat)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="telegram_chat_delete")),
    ] = None,
) -> ResponseTelegramChat:
    chat = await db.get(table_telegram_chat, id)
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Telegram Chat with ID '{id}' not found.",
        )

    # Protected chats answer to the system account only.
    ensure_mutable(chat, user, action="delete")

    try:
        await db.delete(chat)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.TELEGRAM_CHAT_DELETED.value,
            target_resource="telegram_chats",
            target_id=chat.id,
            changes={
                "old": {
                    "telegram_chat_id": chat.telegram_chat_id,
                    "bot_id": chat.bot_id,
                    "user_id": chat.user_id,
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
            detail="Error occurred while deleting Telegram Chat.",
        ) from e

    # --- Invalidate the telegram chats cache (list + details) + dashboard ---
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(CACHE_LIST_PREFIX, CACHE_ITEM_PREFIX, "dash:")
    except Exception:
        pass
    # --- End invalidate ---
    return ResponseTelegramChat(
        status=200,
        message="Telegram Chat deleted successfully.",
        data=id,
    )


@router.patch("/", response_model=ResponseTelegramChat)
async def update_telegram_chat(
    item: EditTelegramChat,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="telegram_chat_update")),
    ] = None,
) -> ResponseTelegramChat:
    """Toggle the activation state of a Telegram chat.

    Only ``is_active`` and ``is_protected`` are accepted. A registered chat
    is bound to its bot; the same immutability restrictions as other chats
    apply (system account can lower protection, regular admins can only raise
    it).
    """
    chat = await db.get(table_telegram_chat, item.id)
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Telegram Chat with ID '{id}' not found.",
        )

    # Protected chats answer to the system account only.
    ensure_mutable(chat, user, action="update", incoming=item)

    old_values = {
        "is_active": chat.is_active,
        "is_protected": chat.is_protected,
    }

    try:
        if item.is_active is not None:
            chat.is_active = item.is_active
        apply_protection_flag(chat, item)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.TELEGRAM_CHAT_UPDATED.value,
            target_resource="telegram_chats",
            target_id=chat.id,
            changes={
                "old": old_values,
                "new": {
                    "is_active": chat.is_active,
                    "is_protected": chat.is_protected,
                },
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the telegram chats cache (list + details) + dashboard ---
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
            detail="Error occurred while modifying Telegram Chat.",
        ) from e

    result = await db.execute(
        select(table_telegram_chat)
        .options(
            joinedload(table_telegram_chat.bot), joinedload(table_telegram_chat.user)
        )
        .where(table_telegram_chat.id == chat.id)
    )
    data = result.unique().scalar_one()

    return ResponseTelegramChat(
        status=200,
        message="Telegram Chat updated successfully.",
        data=data,
    )