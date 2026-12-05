"""Administration of the system audit log.

Read-only listing of the audit entries, protected by the ``audit_log_view``
permission. The dashboard is the only panel that reads the full log; the
end-user panel never exposes it.

The response follows the standard contract ``{status, message, data}`` with
the standard pagination contract (``total_count``, ``page``, ``limit``,
``total_pages``, ``items``).
"""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.v1.schemas.audit_logs import (
    PaginationAuditLogs,
    ResponseAuditLog,
)
from db.postgres import get_db
from models.reference import (
    Admin as SQLAlchemyAdmin,
    AuditLog as table_audit_log,
)
from services.authorization import require_permission


router = APIRouter()


@router.get("/", response_model=ResponseAuditLog)
async def get_audit_logs(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="limit data"),
    ] = 10,
    action: Annotated[str | None, Query(max_length=50)] = None,
    target_resource: Annotated[str | None, Query(max_length=50)] = None,
    actor_id: Annotated[int | None, Query(ge=0)] = None,
    actor_type: Annotated[str | None, Query(max_length=10)] = None,
    status_code: Annotated[int | None, Query(ge=100, le=599)] = None,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="audit_log_view")),
    ] = None,
) -> ResponseAuditLog:
    """Return the audit log entries, most recent first.

    Every filter is optional; an empty result set is a valid answer.
    """
    limit = int(limit)
    query = select(table_audit_log).order_by(table_audit_log.created_at.desc())

    conditions = []
    if action is not None:
        conditions.append(table_audit_log.action == action)
    if target_resource is not None:
        conditions.append(table_audit_log.target_resource == target_resource)
    if actor_id is not None:
        conditions.append(table_audit_log.actor_id == actor_id)
    if actor_type is not None:
        conditions.append(table_audit_log.actor_type == actor_type)
    if status_code is not None:
        conditions.append(table_audit_log.status_code == status_code)

    if conditions:
        query = query.where(and_(*conditions))

    query = query.limit(limit).offset((page - 1) * limit)
    result = await db.execute(query)
    items = list(result.unique().scalars().all())

    count_query = select(func.count()).select_from(table_audit_log)
    if conditions:
        count_query = count_query.where(and_(*conditions))
    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one() or 0
    total_pages = (total_count + limit - 1) // limit if total_count else 0

    return ResponseAuditLog(
        status=200,
        message="success",
        data=PaginationAuditLogs(
            total_count=total_count,
            page=page,
            limit=limit,
            total_pages=total_pages,
            items=items,
        ),
    )
