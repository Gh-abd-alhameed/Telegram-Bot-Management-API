"""The audit log schemas for the administration panel.

The audit log is an append-only, query-only surface: entries are written by
the service layer (``services/audit_service.py``) and read here through the
standard response envelope ``{status, message, data}`` with the standard
pagination contract.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AuditLogEntry(BaseModel):
    """One audit event as returned to a client."""
    model_config = ConfigDict(from_attributes=True)
    id: int
    actor_type: str | None = None
    actor_id: int | None = None
    action: str
    target_resource: str | None = None
    target_id: int | None = None
    changes: dict | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    status_code: int | None = None
    created_at: datetime


class PaginationAuditLogs(BaseModel):
    """The standard pagination envelope used by every listing endpoint."""
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[AuditLogEntry] = []


class ResponseAuditLog(BaseModel):
    """The standard response envelope of the audit log endpoints."""

    status: int = 200
    message: str = ""
    data: (
        PaginationAuditLogs
        | list[AuditLogEntry]
        | AuditLogEntry
        | int
        | None
    ) = None
