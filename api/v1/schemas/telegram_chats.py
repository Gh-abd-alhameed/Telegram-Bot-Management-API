"""Telegram chat schemas shared between panels."""

import html
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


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


class EditTelegramChat(BaseModel):
    """The only field of a telegram chat that can be changed.

    A chat is linked to a Telegram bot and its telegram_chat_id is fixed.
    Only the activation state can be toggled.
    """

    model_config = ConfigDict(extra="forbid")

    id: int = Field(gt=0)
    is_active: bool | None = None
    # Raising the protection (false -> true) is allowed for any caller with
    # this route's permission; lowering it needs the system account, and
    # ensure_mutable rejects that before this value is used.
    is_protected: bool | None = None

    @model_validator(mode="after")
    def check_something_to_change(self) -> "EditTelegramChat":
        """Reject a request that would not change anything."""
        if (
            "is_active" not in self.model_fields_set
            and "is_protected" not in self.model_fields_set
        ):
            raise ValueError(
                "Nothing to change: send 'is_active' and/or 'is_protected'."
            )
        return self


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