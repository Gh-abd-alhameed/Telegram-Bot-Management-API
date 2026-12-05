"""Audit log tests: the `_audit` service helper and the admin read endpoint."""

from sqlalchemy import select

from models.reference import AuditLog as table_audit_log
from services.audit_service import _audit


AUDIT_LOGS_URL = "/api/v1/admin/audit-logs/"


# ------------------------------------------------------------------ service --
async def test_audit_service_writes_one_entry(db_session):
    entry = await _audit(
        db_session,
        actor_type="admin",
        actor_id=1,
        action="MODEL_CREATED",
        target_resource="ai_models",
        target_id=3,
        changes={"new": {"model_identifier": "gpt-4o"}},
        ip_address="127.0.0.1",
        user_agent="pytest",
        status_code=201,
    )

    # The caller owns flush + commit: flushing here assigns the PK without
    # committing, mirroring what a route's commit does implicitly.
    await db_session.flush()

    assert entry.id is not None
    assert entry.actor_type == "admin"
    assert entry.actor_id == 1
    assert entry.action == "MODEL_CREATED"
    assert entry.target_resource == "ai_models"
    assert entry.target_id == 3
    assert entry.changes == {"new": {"model_identifier": "gpt-4o"}}
    assert entry.ip_address == "127.0.0.1"
    assert entry.user_agent == "pytest"
    assert entry.status_code == 201


async def test_audit_service_accepts_system_events(db_session):
    """System-level events carry no actor (actor_type/actor_id are NULL)."""
    entry = await _audit(
        db_session,
        actor_type=None,
        actor_id=None,
        action="SYSTEM_STARTUP",
        target_resource=None,
        target_id=None,
        changes={"message": "startup"},
        ip_address=None,
        user_agent="system-boot",
        status_code=200,
    )

    assert entry.actor_type is None
    assert entry.actor_id is None
    assert entry.action == "SYSTEM_STARTUP"


# ------------------------------------------------------------------ read ----
async def test_admin_audit_logs_endpoint_returns_entries(
    client,
    admin_headers,
    db_session,
):
    await _audit(
        db_session,
        actor_type="admin",
        actor_id=1,
        action="MODEL_CREATED",
        target_resource="ai_models",
        target_id=3,
        changes={"new": {"model_identifier": "gpt-4o"}},
        ip_address="127.0.0.1",
        user_agent="pytest",
        status_code=201,
    )
    await db_session.commit()

    response = await client.get(AUDIT_LOGS_URL, headers=admin_headers)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == 200
    data = body["data"]
    assert data["total_count"] >= 1
    assert data["page"] == 1
    assert data["limit"] == 10
    assert data["total_pages"] >= 1
    items = data["items"]
    assert len(items) >= 1
    first = items[0]
    assert first["action"] == "MODEL_CREATED"
    assert first["target_resource"] == "ai_models"
    assert first["status_code"] == 201


async def test_admin_audit_logs_endpoint_filters_by_action(
    client,
    admin_headers,
    db_session,
):
    await _audit(
        db_session,
        actor_type="admin",
        actor_id=1,
        action="MODEL_CREATED",
        target_resource="ai_models",
        target_id=3,
        changes=None,
        ip_address="127.0.0.1",
        user_agent="pytest",
        status_code=201,
    )
    await _audit(
        db_session,
        actor_type="admin",
        actor_id=1,
        action="USER_LOGIN",
        target_resource="users",
        target_id=2,
        changes=None,
        ip_address="127.0.0.1",
        user_agent="pytest",
        status_code=200,
    )
    await db_session.commit()

    response = await client.get(
        f"{AUDIT_LOGS_URL}?action=MODEL_CREATED",
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["total_count"] >= 1
    for item in data["items"]:
        assert item["action"] == "MODEL_CREATED"


async def test_admin_audit_logs_endpoint_denies_without_permission(
    client,
    limited_headers,
):
    """An admin without `audit_log_view` is answered with 403."""
    response = await client.get(AUDIT_LOGS_URL, headers=limited_headers)

    assert response.status_code == 403


async def test_admin_audit_logs_endpoint_requires_auth(client):
    response = await client.get(AUDIT_LOGS_URL)

    assert response.status_code == 401
