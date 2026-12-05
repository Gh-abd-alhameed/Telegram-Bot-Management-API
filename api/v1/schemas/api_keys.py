"""The API-key schemas that both panels share.

An API key always belongs to an end user. The dashboard creates a key *for*
a user and therefore names the owner; the end-user panel creates a key for
itself and the owner is the authenticated account, so the client cannot
choose it.
"""

import html
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from core.enums import ApiKeyExpiry


class ApiKeyRoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role_name: str
    role_key: str
    is_system: bool = False
    is_protected: bool = False


class ApiKeyOwner(BaseModel):
    """The user who owns the key - nested in the response."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    username: str


class ApiKey(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    name: str
    is_active: bool
    expires_at: datetime | None = None
    created_at: datetime
    is_protected: bool = False
    user: ApiKeyOwner | None = None
    roles: list[ApiKeyRoleResponse] = []


class PaginationApiKeys(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[ApiKey] = []


class AddApiKey(BaseModel):
    """The body of a key creation on behalf of a user.

    The dashboard names the owner, because an administrator may create a
    key for any account.
    """

    user_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=100)
    expiry: ApiKeyExpiry = Field(
        description=(
            "How long the key stays valid: '7d', '1m', '6m', '1y' or "
            "'never' for a key that does not expire."
        ),
        examples=["1m"],
    )
    # A protected key answers to the system account only. A dashboard
    # client may create one directly; the end-user panel cannot.
    is_protected: bool = False

    model_config = ConfigDict(extra="forbid")

    @field_validator("name", mode="before")
    @classmethod
    def escape_text(cls, value: str) -> str:
        if isinstance(value, str):
            return html.escape(value.strip())
        return value


class AddOwnApiKey(BaseModel):
    """The body of a key creation in the end-user panel.

    There is no ``user_id``: the owner is the authenticated account. A
    client must not be able to name a server-managed value.
    """

    name: str = Field(min_length=2, max_length=100)
    expiry: ApiKeyExpiry = Field(
        description=(
            "How long the key stays valid: '7d', '1m', '6m', '1y' or "
            "'never' for a key that does not expire."
        ),
        examples=["1m"],
    )

    model_config = ConfigDict(extra="forbid")

    @field_validator("name", mode="before")
    @classmethod
    def escape_text(cls, value: str) -> str:
        if isinstance(value, str):
            return html.escape(value.strip())
        return value


class AssignRoleToKeySchema(BaseModel):
    api_key_id: int = Field(gt=0)
    api_key_role_id: int = Field(gt=0)

    model_config = ConfigDict(extra="forbid")


class CreatedApiKey(BaseModel):
    """Key creation response - raw key returned only once and only once"""

    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    name: str
    is_active: bool
    expires_at: datetime | None = None
    created_at: datetime
    is_protected: bool = False
    roles: list[ApiKeyRoleResponse] = []
    key: str  # ⚠️ Raw key - appears only once at creation and cannot be retrieved later


class ResponseApiKey(BaseModel):
    status: int
    message: str
    data: (
        ApiKey
        | list[ApiKey]
        | CreatedApiKey
        | PaginationApiKeys
        | int
        | None
    ) = None
