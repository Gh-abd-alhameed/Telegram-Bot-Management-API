"""Telegram Bot API client and bot-registration workflow.

The bot token is a full-control credential: it travels to Telegram inside
the request path, so it must never be logged, never embedded in an error
message, and never returned to a client.

The registration workflow verifies a bot with Telegram *before* it is
stored, and registers the webhook with Telegram *before* the row is
committed. A bot that exists in the database is therefore always a bot
that Telegram can reach.
"""

import json
import logging
import re
import secrets
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app_logging import logger
from core.enums import TelegramBotType
from helper.utils import build_telegram_webhook_url
from models.reference import TelegramBot


TELEGRAM_API_BASE = "https://api.telegram.org"
TELEGRAM_TIMEOUT_SECONDS = 10

# The header Telegram uses to send the webhook secret back to us.
SECRET_HEADER = "X-Telegram-Bot-Api-Secret-Token"

# A Telegram bot token looks like "<numeric id>:<secret>". The shape is
# checked before calling Telegram so an obviously wrong value is
# rejected immediately instead of after a network round trip.
BOT_TOKEN_PATTERN = re.compile(r"^\d+:[A-Za-z0-9_-]+$")

# The token inside a Telegram request URL, as it appears in a log line.
_TOKEN_IN_URL = re.compile(r"(/bot)\d+:[A-Za-z0-9_-]+(?=/|\b)")


class _RedactBotToken(logging.Filter):
    """Strip the bot token out of a log record before any handler sees it.

    httpx logs the full request URL at INFO level, and the Telegram URL
    carries the bot token. Without this filter the token would end up in
    the application log as soon as the root logger is at INFO.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:  # pragma: no cover - a malformed record
            return True
        if "/bot" not in message:
            return True
        record.msg = _TOKEN_IN_URL.sub(r"\1<token>", message)
        record.args = ()
        return True


def _install_token_redaction() -> None:
    """Attach the redaction filter to the httpx logger (once)."""
    httpx_logger = logging.getLogger("httpx")
    if not any(isinstance(f, _RedactBotToken) for f in httpx_logger.filters):
        httpx_logger.addFilter(_RedactBotToken())


_install_token_redaction()


class TelegramError(Exception):
    """A call to the Telegram Bot API failed."""


class TelegramAuthError(TelegramError):
    """Telegram rejected the bot token."""


class TelegramUnavailableError(TelegramError):
    """The Telegram Bot API could not be reached."""


@dataclass(frozen=True)
class TelegramBotIdentity:
    """Who Telegram says the bot behind a token is."""

    id: int
    username: str
    first_name: str
    is_bot: bool


async def _call(token: str, method: str, **params: Any) -> Any:
    """Call a Telegram Bot API method and return its ``result`` field.

    The request URL contains the bot token, so it is never logged and
    never included in an error message.
    """
    url = f"{TELEGRAM_API_BASE}/bot{token}/{method}"

    try:
        async with httpx.AsyncClient(timeout=TELEGRAM_TIMEOUT_SECONDS) as client:
            response = await client.post(url, data=params)
    except httpx.HTTPError:
        # The exception may embed the request URL, which carries the token,
        # so it is suppressed instead of chained.
        raise TelegramUnavailableError(
            "The Telegram API could not be reached."
        ) from None

    if response.status_code == status.HTTP_401_UNAUTHORIZED:
        raise TelegramAuthError("Telegram rejected the bot token.")

    if response.status_code != status.HTTP_200_OK:
        raise TelegramError(
            f"Telegram returned HTTP {response.status_code}."
        )

    try:
        payload = response.json()
    except ValueError:
        raise TelegramError(
            "Telegram returned an unreadable response."
        ) from None

    if not isinstance(payload, dict) or not payload.get("ok"):
        description = ""
        if isinstance(payload, dict):
            description = str(payload.get("description", ""))
        if "unauthorized" in description.lower():
            raise TelegramAuthError("Telegram rejected the bot token.")
        raise TelegramError(
            f"Telegram refused the request: {description or 'unknown error'}"
        )
    return payload.get("result")


async def get_bot_identity(token: str) -> TelegramBotIdentity:
    """Ask Telegram which bot a token belongs to.

    This is the verification step: an invalid or revoked token is
    rejected by Telegram, so a bot is never stored that cannot work.
    """
    result = await _call(token, "getMe")

    if not isinstance(result, dict):
        raise TelegramError("Telegram returned an unexpected bot identity.")

    return TelegramBotIdentity(
        id=int(result.get("id") or 0),
        username=str(result.get("username") or ""),
        first_name=str(result.get("first_name") or ""),
        is_bot=bool(result.get("is_bot", False)),
    )


async def set_webhook(
    token: str,
    url: str,
    secret_token: str,
) -> None:
    """Register the webhook URL with Telegram.

    The secret token is what Telegram sends back in the
    ``X-Telegram-Bot-Api-Secret-Token`` header, and it is the only
    credential protecting the webhook endpoint.
    """
    await _call(
        token,
        "setWebhook",
        url=url,
        secret_token=secret_token,
        # Telegram expects a JSON serialized array here, not a repeated
        # form field. A form encoded list is silently ignored and the bot
        # would receive every update type.
        allowed_updates=json.dumps(["message"]),
    )


async def delete_webhook(token: str) -> None:
    """Remove the webhook registration so Telegram stops posting updates."""
    await _call(token, "deleteWebhook", drop_pending_updates="true")


async def get_webhook_info(token: str) -> Dict[str, Any]:
    """Return the webhook registration Telegram currently holds."""
    result = await _call(token, "getWebhookInfo")
    return result if isinstance(result, dict) else {}


async def register_bot(
    db: AsyncSession,
    *,
    name: str,
    bot_token: str,
    bot_type: TelegramBotType,
    user_id: Optional[int] = None,
    admin_id: Optional[int] = None,
    api_key_id: Optional[int] = None,
    department_id: Optional[int] = None,
    is_active: bool = True,
    is_protected: bool = False,
) -> TelegramBot:
    """Verify a bot with Telegram, register its webhook and store it.

    The webhook secret is generated here and is never returned to the
    client: the server talks to Telegram, so the administrator never has
    to see or copy it.

    The row is flushed (not committed) before the webhook URL is built,
    because the URL contains the bot id. The commit happens only after
    Telegram accepted the webhook, and a failed commit removes the
    webhook registration again so the two systems never disagree.
    """
    identity = await get_bot_identity(bot_token)

    secret = secrets.token_urlsafe(32)

    bot = TelegramBot(
        name=name,
        bot_username=identity.username or None,
        bot_token=bot_token,
        bot_type=bot_type.value,
        user_id=user_id,
        admin_id=admin_id,
        api_key_id=api_key_id,
        department_id=department_id,
        webhook_secret_token=secret,
        is_active=is_active,
        is_protected=is_protected,
    )
    db.add(bot)

    # `flush` sends the INSERT and assigns the id without committing.
    await db.flush()
    bot.webhook_url = build_telegram_webhook_url(bot.id)

    try:
        await set_webhook(bot_token, bot.webhook_url, secret)
    except TelegramError:
        await db.rollback()
        raise

    try:
        await db.commit()
    except Exception:
        await db.rollback()
        # Telegram already points at the webhook, but the bot is not
        # stored: undo the external side effect as well.
        try:
            await delete_webhook(bot_token)
        except TelegramError:
            logger.warning(
                "Could not remove the Telegram webhook of a bot that "
                "failed to be stored."
            )
        raise

    return bot


async def unregister_bot(bot: TelegramBot) -> None:
    """Remove the webhook registration of a bot.

    A failure is not fatal: the bot is deleted anyway, and the webhook
    endpoint answers 404 for an unknown bot id.
    """
    try:
        await delete_webhook(bot.bot_token)
    except TelegramError as exc:
        logger.warning(
            f"Could not remove the Telegram webhook of bot {bot.id}: {exc}"
        )
