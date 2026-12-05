"""AI-related schemas that are shared between admin and user interfaces.

These schemas are designed to be compatible with OpenAI's API structure while maintaining
security and flexibility for our internal AI model management.
"""

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator
from typing import List, Optional, Union, Annotated
import html
from pydantic import ValidationInfo
from helper.utils import mask_secret


class SimpleChatRequest(BaseModel):
    """Simplified request schema for chat completion (OpenAI-compatible)."""
    model: str = Field(..., description="Model identifier (e.g., 'gpt-4o', 'bge-m3')")
    message: str = Field(..., min_length=1, description="Message content from user")
    stream: bool = Field(False, description="Whether to stream results")

    @field_validator("model", mode="before")
    @classmethod
    def validate_model(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Model identifier cannot be empty")
        return v.strip()


class SearchRequest(BaseModel):
    """Request schema for semantic search."""
    q: str = Field(..., min_length=1, description="Text to search for")
    limit: int = Field(5, ge=1, le=10, description="Maximum number of results (max 10)")

    @field_validator("q", mode="before")
    @classmethod
    def sanitize_query(cls, value: str) -> str:
        """Sanitize the search query to prevent injection attacks."""
        if not value.strip():
            raise ValueError("Query text cannot be empty")
        return value.strip()


class SearchResult(BaseModel):
    """Single search result item."""
    id: int
    title: str
    data_source_type: str
    content: str = Field(..., description="The retrieved dataset content.")


class SearchResponse(BaseModel):
    """Response schema for semantic search."""
    status: int = 200
    message: str = "success"
    data: List[SearchResult]


# Valid roles for OpenAI chat completion
VALID_ROLES = ("system", "user", "assistant", "tool", "function")


class ChatMessage(BaseModel):
    """Message structure for chat completion, compatible with OpenAI format."""
    role: Annotated[str, Field(..., description="Role of the message: 'system', 'user', 'assistant', 'tool', or 'function'")]
    content: Annotated[Optional[str], Field(default=None, description="Message content (can be null for tool messages")]
    tool_calls: Optional[List[dict]] = Field(default=None, description="Tool calls (for assistant messages)")
    name: Optional[str] = Field(default=None, description="Name of the tool or assistant")
    id: Optional[str] = Field(default=None, description="ID of the tool call")

    @field_validator("role", mode="before")
    @classmethod
    def validate_role(cls, v: str) -> str:
        """Validate that role is one of the allowed values."""
        if isinstance(v, str) and v not in VALID_ROLES:
            raise ValueError(f"role must be one of {VALID_ROLES}")
        return v

    @field_validator("content", mode="before")
    @classmethod
    def validate_content(cls, v: Optional[str]) -> Optional[str]:
        """Content can be None for tool messages."""
        if v is None:
            return v
        if not isinstance(v, str):
            return v
        stripped = v.strip()
        return stripped if stripped else ""


class ChatChoice(BaseModel):
    """A single chat completion choice."""
    message: Optional[ChatMessage] = None
    index: int = 0
    delta: Optional[dict] = None
    finish_reason: Optional[str] = None
    stream: bool = False


class ChatRequest(BaseModel):
    """Request schema for chat completion (OpenAI-compatible)."""
    model: str = Field(..., description="Model identifier (e.g., 'gpt-4o', 'bge-m3')")
    messages: List[ChatMessage] = Field(..., min_items=1)
    stream: bool = Field(False, description="Whether to stream results")
    temperature: float = Field(
        1.0,
        ge=0.0,
        le=2.0,
        description="Temperature for randomness (0.0-2.0, default 1.0)"
    )
    top_p: float = Field(
        1.0,
        ge=0.0,
        le=1.0,
        description="Nucleus sampling probability (0.0-1.0, default 1.0)"
    )
    max_tokens: Optional[int] = Field(
        None,
        ge=1,
        le=8192,
        description="Maximum tokens to generate"
    )
    stop: Optional[Union[str, List[str]]] = Field(
        None,
        description="Stop sequences (string or list)"
    )
    presence_penalty: float = Field(
        0.0,
        ge=-2.0,
        le=2.0,
        description="Penalty for repeating tokens"
    )
    frequency_penalty: float = Field(
        0.0,
        ge=-2.0,
        le=2.0,
        description="Penalty for frequently used tokens"
    )
    user: Optional[str] = Field(
        None,
        max_length=2000,
        description="User identifier (max 2000 chars)"
    )

    @field_validator("model", mode="before")
    @classmethod
    def validate_model(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Model identifier cannot be empty")
        return v.strip()


class ChatResponse(BaseModel):
    """Response schema for chat completion."""
    object: str = "chat.completion"
    created: int = Field(..., description="Timestamp of creation")
    id: str = Field(..., description="Unique identifier for this completion")
    model: str = Field(..., description="Model that was requested")
    choices: List[ChatChoice] = Field(..., description="List of completion choices")
    usage: Optional[dict] = Field(None, description="Token usage statistics")


class ModelInfo(BaseModel):
    """Information about a single AI model."""
    id: int
    model_identifier: str
    backend_model_name: str
    provider_type: str
    is_enabled: bool
    owned_by: str


class AiServer(BaseModel):
    """Representation of an AI server."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    provider_type: str
    base_url: str
    api_key: str | None
    is_active: bool
    timeout_seconds: int
    priority: int

    @field_serializer("api_key")
    def _mask_api_key(self, value: str | None) -> str | None:
        """The upstream provider key is a secret and is never returned."""
        return mask_secret(value)


class AddAiServer(BaseModel):
    """Schema for adding a new AI server."""
    name: str = Field(min_length=2, max_length=100, examples=["Local vLLM Server"])
    provider_type: str = Field(max_length=50, examples=["openai_compatible"])
    base_url: str = Field(min_length=10, examples=["http://192.168.1.50:8000/v1"])
    api_key: str | None = Field(max_length=255, examples=["sk-1234567890abcdef"], default=None)
    is_active: bool = Field(default=True)
    timeout_seconds: int = Field(gt=0, examples=[60])
    priority: int = Field(ge=0, examples=[1])

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            # Convert special characters like < > & " ' to safe HTML Entities
            return html.escape(value.strip())
        return value


class EditAiServer(BaseModel):
    """Schema for editing an existing AI server (the provider key lives in its own endpoint)."""
    id: int = Field(gt=0, examples=[1])
    name: str = Field(min_length=2, max_length=100, examples=["Local vLLM Server"])
    provider_type: str = Field(max_length=50, examples=["openai_compatible"])
    base_url: str = Field(min_length=10, examples=["http://192.168.1.50:8000/v1"])
    is_active: bool = Field(default=True)
    timeout_seconds: int = Field(gt=0, examples=[60])
    priority: int = Field(ge=0, examples=[1])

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
    api_key: str = Field(min_length=10, max_length=255, examples=["sk-1234567890abcdef"])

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
    items: List[AiServer] = []


class ResponseAiServer(BaseModel):
    status: int
    message: str
    data: Union[AiServer, List[AiServer], PaginationAiServer, int, None] = None