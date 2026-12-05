"""Schemas for AI Models API."""

from datetime import datetime
from typing import Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator

# ──────────────────────────────────────────────────────────────
# Response schemas
# ──────────────────────────────────────────────────────────────


class AiModelResponse(BaseModel):
    """Full representation of an AI model."""

    id: int
    model_identifier: str
    backend_model_name: str
    server_id: int
    server_name: str
    model_capability: Literal["chat", "embeddings", "both"]
    max_context_tokens: int = 0
    owned_by: str
    is_enabled: bool = True
    is_protected: bool = False

    model_config = ConfigDict(from_attributes=True)


class AddAiModel(BaseModel):
    """Schema for creating a new AI model."""

    model_identifier: str
    backend_model_name: str
    server_id: int
    model_capability: Literal["chat", "embeddings", "both"]
    max_context_tokens: int = 0
    owned_by: str
    is_enabled: bool = True
    is_protected: bool = False

    model_config = ConfigDict(extra="forbid")


class EditAiModel(BaseModel):
    """Schema for updating an existing AI model (PATCH). All fields are optional."""

    id: int = Field(gt=0)
    model_identifier: Optional[str] = None
    backend_model_name: Optional[str] = None
    server_id: Optional[int] = None
    model_capability: Optional[Literal["chat", "embeddings", "both"]] = None
    max_context_tokens: Optional[int] = None
    owned_by: Optional[str] = None
    is_enabled: Optional[bool] = None
    is_protected: Optional[bool] = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def check_something_to_change(self) -> "EditAiModel":
        """Reject a request that would not change anything."""
        if (
            "model_identifier" not in self.model_fields_set
            and "backend_model_name" not in self.model_fields_set
            and "server_id" not in self.model_fields_set
            and "model_capability" not in self.model_fields_set
            and "max_context_tokens" not in self.model_fields_set
            and "owned_by" not in self.model_fields_set
            and "is_enabled" not in self.model_fields_set
            and "is_protected" not in self.model_fields_set
        ):
            raise ValueError("Nothing to change: send at least one field to update.")
        return self


# ──────────────────────────────────────────────────────────────
# Pagination schemas
# ──────────────────────────────────────────────────────────────


class PaginationAiModels(BaseModel):
    """Paginated list of AI models."""

    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[AiModelResponse] = []


class ResponseAiModels(BaseModel):
    """Response wrapper for a single AI model (used in detail and create/update)."""

    status: int
    message: str
    data: AiModelResponse | int


class ResponseAiModelsList(BaseModel):
    """Response wrapper for a paginated list of AI models."""

    status: int
    message: str
    data: PaginationAiModels
