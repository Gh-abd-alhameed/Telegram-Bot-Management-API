"""The Telegram bot schemas that both panels share.

A bot belongs either to the platform (``bot_type="system"``) or to an end
user (``bot_type="user"``). The dashboard registers system bots, the
end-user panel registers user bots, and the type is never chosen by a
client.

The bot token is deliberately absent from the response schema: it grants
full control over the bot, and the client that registered it already knows
it. The webhook secret is absent as well - it never leaves the server.
"""

import html
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from core.enums import TelegramBotType
from services.telegram_service import BOT_TOKEN_PATTERN


class TelegramUserNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    username: str


class TelegramApiKeyNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class TelegramDepartmentNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str


class TelegramBot(BaseModel):
    """A registered bot as it is exposed to the API.

    The bot token is not part of this schema at all: it is a credential
    that grants full control over the bot, and it must never travel back
    to a client.
    """

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    bot_username: str | None
    bot_type: TelegramBotType
    user_id: int | None
    department_id: int | None
    webhook_url: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    # A protected bot can only be modified or deleted by a system account.
    is_protected: bool = False

    user: TelegramUserNested | None = None
    api_key: TelegramApiKeyNested | None = None
    department: TelegramDepartmentNested | None = None


class AddTelegramBot(BaseModel):
    """The body of a bot registration.

    Only the display name, the token and the optional department are
    accepted. The bot type, the owner, the webhook URL and the webhook
    secret are server-managed and are rejected when a client sends them.
    """

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=100)
    bot_token: str = Field(min_length=10, max_length=200)
    department_id: int | None = None
    api_key_id: int | None = Field(default=None, gt=0)
    is_active: bool = True
    # Only meaningful for a dashboard registration; the end-user panel
    # ignores it because its own route does not pass it on.
    is_protected: bool = False

    @field_validator("name", mode="before")
    @classmethod
    def escape_text(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return html.escape(value.strip())
        return value

    @field_validator("bot_token")
    @classmethod
    def check_bot_token_shape(cls, value: str) -> str:
        """Reject an obviously malformed token before calling Telegram."""
        cleaned = value.strip()
        if not BOT_TOKEN_PATTERN.match(cleaned):
            raise ValueError(
                "The bot token must look like '<numeric id>:<secret>'."
            )
        return cleaned


class EditTelegramBot(BaseModel):
    """The only fields of a registered bot that can be changed.

    A registered bot is bound to Telegram: its token, its username, its
    owner, its department and its webhook cannot change. Only the display
    name and the activation state can - everything else is rejected with a
    422 by the ``extra="forbid"`` rule.

    Both fields are optional, and only the ones that are actually sent are
    applied: a request that renames a bot must not pause it.
    """

    model_config = ConfigDict(extra="forbid")

    id: int
    name: str | None = Field(default=None, min_length=2, max_length=100)
    is_active: bool | None = None
    # Raising the protection (false -> true) is allowed for any caller with
    # this route's permission; lowering it needs the system account, and
    # ensure_mutable rejects that before this value is used.
    is_protected: bool | None = None

    @field_validator("name", mode="before")
    @classmethod
    def escape_text(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return html.escape(value.strip())
        return value

    @model_validator(mode="after")
    def check_something_to_change(self) -> "EditTelegramBot":
        """Reject a request that would not change anything."""
        if (
            "name" not in self.model_fields_set
            and "is_active" not in self.model_fields_set
            and "is_protected" not in self.model_fields_set
        ):
            raise ValueError(
                "Nothing to change: send 'name' and/or 'is_active'."
            )
        return self


class WebhookStatus(BaseModel):
    """The webhook registration Telegram currently holds for a bot."""

    url: str | None = None
    pending_update_count: int = 0
    last_error_message: str | None = None
    last_error_date: int | None = None
    allowed_updates: list[str] = []
    has_custom_certificate: bool = False


class PaginationTelegramBots(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[TelegramBot] = []


class ResponseTelegramBot(BaseModel):
    status: int
    message: str
    data: (
        TelegramBot
        | list[TelegramBot]
        | PaginationTelegramBots
        | WebhookStatus
        | int
        | None
    ) = None
