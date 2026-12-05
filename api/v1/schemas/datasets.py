"""The dataset schemas that both panels share.

A training dataset has exactly one owner: a dashboard account or an end
user. The row itself is the same on both sides, so the schemas live here.
The request bodies differ: the dashboard names the scope and the department
it writes into, while the end user gets those from their own profile.
"""

import html

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OwnerUser(BaseModel):
    """End user who owns a document created from the user panel."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    username: str


class OwnerAdmin(BaseModel):
    """Admin who created a document from the dashboard."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    username: str


class DatasetScope(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str


class DatasetDepartment(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class Dataset(BaseModel):
    """A dataset row with exactly one owner (user or admin)."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    data_source_type: str
    source: str
    source_url_or_path: str
    title: str
    content: str
    doc_type: str
    year: int
    page: int
    chunk_index: int
    parent_document_id: int | None = None
    user_id: int | None = None
    admin_id: int | None = None
    scope_id: int
    department_id: int
    department_ids: list[int]
    scope_ids: list[int]
    is_verified_for_training: bool
    quality_score: int
    is_protected: bool = False
    processing_status: int
    user: OwnerUser | None = None
    admin: OwnerAdmin | None = None
    scope: DatasetScope | None = None
    department: DatasetDepartment | None = None
    categories: list[CategoryResponse] = []


class ChunkInput(BaseModel):
    title: str = Field(..., max_length=255)
    content: str
    page: int | None = None
    chunk_index: int = 0
    parent_document_id: int | None = None
    quality_score: float | None = None
    is_verified_for_training: bool = False
    model_config = ConfigDict(extra="forbid")


class AddBulkDataset(BaseModel):
    source: str
    source_url_or_path: str | None = None
    data_source_type: str
    doc_type: str
    scope_id: int | None = None
    department_id: int | None = None
    scope_ids: list[int] | None = None
    department_ids: list[int] | None = None
    is_protected: bool = False
    year: int | None = None
    chunks: list[ChunkInput] = Field(min_items=1)

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value, info):
        if isinstance(value, str):
            # Sanitize text fields from HTML injection
            return html.escape(value.strip())
        return value


class AddDataset(BaseModel):
    """The body of a dataset creation.
    The owner and the placement are decided by the server: the dashboard
    writes the administrator as the owner, the end-user panel writes the
    authenticated user and takes the scope and the department from their
    profile.
    """

    data_source_type: str = Field(
        min_length=2,
        max_length=50,
        pattern=r"^[a-zA-Z0-9\s_\-]+$",
        description="Source type (e.g., 'news', 'document pdf')",
        examples=["news"],
    )
    source: str = Field(min_length=2, description="Original content source")
    source_url_or_path: str = Field(min_length=2, description="File path or link")
    title: str = Field(min_length=2, max_length=500)
    content: str = Field(min_length=2)
    doc_type: str = Field(
        min_length=2,
        max_length=100,
        pattern=r"^[a-zA-Z0-9\s_\-]+$",
        description="File format (e.g., 'text file', 'word file')",
        examples=["text file"],
    )
    scope_id: int | None = Field(
        default=None,
        gt=0,
        description=(
            "Scope/branch. The dashboard names it; the end-user panel takes "
            "the scope of the authenticated profile."
        ),
    )
    department_id: int | None = Field(
        default=None,
        gt=0,
        description=(
            "Department. The dashboard names it; the end-user panel takes "
            "the department of the authenticated profile."
        ),
    )
    department_ids: list[int] | None = Field(
        default=None,
        description="List of department IDs for filtering",
    )
    scope_ids: list[int] | None = Field(
        default=None,
        description="List of scope IDs for filtering",
    )
    year: int | None = None
    page: int = Field(default=0, ge=0)
    chunk_index: int = Field(default=0, ge=0)
    parent_document_id: int | None = Field(
        default=None,
        gt=0,
        description="Parent document (when adding a chunk to an existing document)",
    )
    is_verified_for_training: bool = False
    quality_score: int = Field(default=1, ge=1, le=5)
    is_protected: bool = False

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value, info):
        if isinstance(value, str):
            # Sanitize text fields from HTML injection
            return html.escape(value.strip())
        return value


class EditDataset(BaseModel):
    id: int = Field(gt=0)
    data_source_type: str 
    source: str 
    source_url_or_path: str 
    title: str = Field(min_length=2, max_length=500)
    content: str = Field(min_length=2)
    doc_type: str 
    scope_id: int | None = Field(default=None, gt=0)
    department_id: int | None = Field(default=None, gt=0)
    department_ids: list[int] | None = Field(default=None)
    scope_ids: list[int] | None = Field(default=None)
    year: int | None = None
    page: int = Field(default=0, ge=0)
    chunk_index: int = Field(default=0, ge=0)
    is_verified_for_training: bool = False
    quality_score: int = Field(default=1, ge=1, le=5)
    # Raising the protection (false -> true) is allowed for any caller with
    # this route's permission; lowering it needs the system account.
    is_protected: bool | None = None
    # The owner is fixed at creation and is never changed by an edit.

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value, info):
        if isinstance(value, str):
            return html.escape(value.strip())
        return value


class PaginationDatasets(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[Dataset] = []


class ResponseDataset(BaseModel):
    status: int
    message: str
    data: Dataset | list[Dataset] | PaginationDatasets | int | None = None
