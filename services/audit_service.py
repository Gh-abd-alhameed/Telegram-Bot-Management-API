"""System-wide audit log service.

Every notable operation goes through the ``_audit`` helper, which appends
one row to the ``audit_logs`` table. The full contract lives in
``strategies/10_AUDIT_LOG_STRATEGY.md``.

The helper is deliberately thin: it does not know about any domain entity,
it only persists the facts it is given. Routes / services decide the actor,
the action and the changed payload.
"""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from models.reference import AuditLog


async def _audit(
    db: AsyncSession,
    *,
    actor_type: str | None,
    actor_id: int | None,
    action: str,
    target_resource: str | None,
    target_id: int | None,
    changes: dict[str, Any] | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    status_code: int | None = None,
) -> AuditLog:
    """Append one audit entry to the session.

    The caller (route handler or service layer) is responsible for calling
    ``await db.commit()`` after ``_audit()`` to persist the audit entry
    within the same transaction as the business operation. The pending
    entry is flushed implicitly by that commit, so it persists atomically
    with the business change; no explicit flush is needed here.
    """
    entry = AuditLog(
        actor_type=actor_type,
        actor_id=actor_id,
        action=action,
        target_resource=target_resource,
        target_id=target_id,
        changes=changes,
        ip_address=ip_address,
        user_agent=user_agent,
        status_code=status_code,
    )
    db.add(entry)
    return entry
