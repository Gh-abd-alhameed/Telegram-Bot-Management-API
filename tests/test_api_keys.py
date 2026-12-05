"""API-key lifecycle: one-time display, storage, verification and permissions."""

import pytest
from sqlalchemy import event, select

from db.postgres import engine
from helper.utils import hash_api_key
from models.reference import ApiKey, api_key_roles_assoc
from services.api_key_authorization import find_active_api_key
from services.unified_authorization import AuthPrincipal, require_unified_permission

# Wrong secrets are intentionally long: PyJWT warns about HMAC keys below
# 32 bytes (RFC 7518 §3.2), and the test only needs the signature to mismatch.
_LONG_WRONG_SECRET = "wrong-secret-long-enough-to-satisfy-rfc7518-hmac-sha256"


async def _create_key(client, admin_headers, seeded, name="Service Key", **extra):
    payload = {
        "user_id": seeded["regular"].id,
        "name": name,
        "expiry": "1m",
    }
    payload.update(extra)
    response = await client.post(
        "/api/v1/admin/api-keys/",
        json=payload,
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


def _bare_request():
    """A minimal Request for calling dependencies directly.

    ``get_current_principal`` now takes ``request`` (it stamps the caller's
    identity onto ``request.state`` for the rate-limit counters), so direct
    calls in tests must supply one. The scope carries no headers, which is
    exactly the state of the tested calls (no Bearer token, no API key).
    """
    from starlette.requests import Request

    return Request(
        {
            "type": "http",
            "scheme": "http",
            "server": ("testserver", 80),
            "client": ("127.0.0.1", 54321),
            "method": "GET",
            "path": "/",
            "query_string": b"",
            "headers": [],
        }
    )


async def test_create_api_key_returns_raw_key_once(client, admin_headers, seeded, db_session):
    created = await _create_key(client, admin_headers, seeded)
    raw_key = created["key"]
    assert raw_key and len(raw_key) >= 32
    assert created["name"] == "Service Key"
    assert created["is_active"] is True


async def test_api_key_is_stored_hashed_not_plaintext(
    client, admin_headers, seeded, db_session
):
    created = await _create_key(client, admin_headers, seeded)
    raw_key = created["key"]

    stored = (
        await db_session.execute(select(ApiKey).where(ApiKey.id == created["id"]))
    ).scalar_one()

    assert stored.key_hash != raw_key
    assert len(stored.key_hash) == 64  # SHA-256 digest as hexadecimal
    assert int(stored.key_hash, 16) >= 0
    # The stored digest is what the lookup compares against.
    assert stored.key_hash == hash_api_key(raw_key)
    await db_session.refresh(stored)


async def test_list_and_detail_never_expose_the_key(
    client, admin_headers, seeded, db_session
):
    created = await _create_key(client, admin_headers, seeded)
    raw_key = created["key"]

    listing = await client.get("/api/v1/admin/api-keys/", headers=admin_headers)
    assert listing.status_code == 200
    assert raw_key not in listing.text
    assert "key_hash" not in listing.text

    detail = await client.get(
        f"/api/v1/admin/api-keys/{created['id']}", headers=admin_headers
    )
    assert detail.status_code == 200
    assert raw_key not in detail.text
    assert "key_hash" not in detail.text


async def test_api_key_authentication_succeeds_with_the_raw_key(
    client, admin_headers, seeded, db_session
):
    """The stored digest must match the raw key that was handed out."""
    created = await _create_key(client, admin_headers, seeded)
    raw_key = created["key"]

    api_key = await find_active_api_key(raw_api_key=raw_key, db=db_session)
    assert api_key.id == created["id"]
    assert api_key.is_active is True


async def test_api_key_lookup_uses_a_single_indexed_query(
    client, admin_headers, seeded, db_session
):
    """The verification must cost one query, not a scan over every key."""
    for index in range(5):
        await _create_key(client, admin_headers, seeded, name=f"Key {index}")

    statements: list[str] = []

    def _record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(engine.sync_engine, "before_cursor_execute", _record)
    try:
        created = await _create_key(client, admin_headers, seeded, name="Lookup")
        statements.clear()
        await find_active_api_key(raw_api_key=created["key"], db=db_session)
    finally:
        event.remove(engine.sync_engine, "before_cursor_execute", _record)

    selects = [
        statement
        for statement in statements
        if "FROM api_keys" in statement
    ]
    assert len(selects) == 1, (
        f"the key lookup must be a single indexed query, got {len(selects)}"
    )
    # The lookup must filter on the digest, never fetch every stored key.
    assert "key_hash =" in selects[0], (
        "the lookup must filter on key_hash instead of scanning the table"
    )


async def test_stored_digest_cannot_be_used_as_a_credential(
    client, admin_headers, seeded, db_session
):
    """Pass-the-hash must not work: the digest is a lookup value only."""
    created = await _create_key(client, admin_headers, seeded)
    stored = (
        await db_session.execute(select(ApiKey).where(ApiKey.id == created["id"]))
    ).scalar_one()

    with pytest.raises(Exception) as exc_info:
        await find_active_api_key(raw_api_key=stored.key_hash, db=db_session)
    assert getattr(exc_info.value, "status_code", None) == 401


async def test_api_key_authentication_rejects_an_unknown_key(
    client, admin_headers, seeded, db_session
):
    await _create_key(client, admin_headers, seeded)
    with pytest.raises(Exception) as exc_info:
        await find_active_api_key(raw_api_key="not-a-real-key", db=db_session)
    assert getattr(exc_info.value, "status_code", None) == 401


async def test_api_key_authentication_rejects_an_inactive_key(
    client, admin_headers, seeded, db_session
):
    created = await _create_key(client, admin_headers, seeded)
    key = (
        await db_session.execute(select(ApiKey).where(ApiKey.id == created["id"]))
    ).scalar_one()
    key.is_active = False
    await db_session.commit()

    with pytest.raises(Exception) as exc_info:
        await find_active_api_key(raw_api_key=created["key"], db=db_session)
    assert getattr(exc_info.value, "status_code", None) == 401


async def test_api_key_of_an_inactive_user_is_rejected(
    client, admin_headers, seeded, db_session
):
    """A key owned by a deactivated account must stop working."""
    from helper.utils import get_password_hash
    from models.reference import User
    from services.unified_authorization import get_current_principal

    inactive = User(
        name="Inactive Owner",
        username="inactiveowner",
        email="inactiveowner@example.com",
        password=get_password_hash("User@12345"),
        department_id=seeded["department"].id,
        scope_id=seeded["scope"].id,
        is_active=False,
    )
    db_session.add(inactive)
    await db_session.commit()

    response = await client.post(
        "/api/v1/admin/api-keys/",
        json={"user_id": inactive.id, "name": "Inactive Owner Key", "expiry": "1m"},
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    created = response.json()["data"]

    # The key itself is valid; the owner is not, so the request is refused.
    with pytest.raises(Exception) as exc_info:
        await get_current_principal(
            token=None,
            raw_api_key=created["key"],
            request=_bare_request(),
            db=db_session,
        )
    assert getattr(exc_info.value, "status_code", None) == 401


async def test_unified_permission_requires_the_key_to_hold_the_permission(
    client, admin_headers, seeded, db_session
):
    """An API key may not act with permissions that were never granted to it."""
    created = await _create_key(client, admin_headers, seeded)
    api_key = (
        await db_session.execute(select(ApiKey).where(ApiKey.id == created["id"]))
    ).scalar_one()

    principal = AuthPrincipal(
        user=seeded["regular"], auth_type="api_key", api_key=api_key
    )
    dependency = require_unified_permission(permission_code="user_view")

    # The key has no role yet -> the permission is not granted.
    with pytest.raises(Exception) as exc_info:
        await dependency(principal=principal, db=db_session)
    assert getattr(exc_info.value, "status_code", None) == 403

    # Grant the permission through an API-key role -> access is allowed.
    await db_session.execute(
        api_key_roles_assoc.insert().values(
            api_key_id=api_key.id, role_id=seeded["api_key_role"].id
        )
    )
    from models.reference import api_key_role_permissions

    permission = seeded["permissions"]["user_view"]
    await db_session.execute(
        api_key_role_permissions.insert().values(
            api_key_role_id=seeded["api_key_role"].id, permission_id=permission.id
        )
    )
    await db_session.commit()

    user = await dependency(principal=principal, db=db_session)
    assert user.id == seeded["regular"].id


async def test_unified_permission_rejects_an_invalid_jwt_without_fallback(
    client, admin_headers, seeded, db_session
):
    """An invalid JWT must never silently fall back to API-key authentication."""
    import jwt

    from services.unified_authorization import get_current_principal

    forged = jwt.encode({"sub": "adminuser"}, _LONG_WRONG_SECRET, algorithm="HS256")
    with pytest.raises(Exception) as exc_info:
        await get_current_principal(
            token=forged,
            raw_api_key=None,
            request=_bare_request(),
            db=db_session,
        )
    assert getattr(exc_info.value, "status_code", None) == 401


async def test_assign_role_to_key(client, admin_headers, seeded):
    created = await _create_key(client, admin_headers, seeded)

    response = await client.post(
        "/api/v1/admin/api-keys/assign-role",
        json={
            "api_key_id": created["id"],
            "api_key_role_id": seeded["api_key_role"].id,
        },
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"] == seeded["api_key_role"].id


async def test_assign_same_role_twice_returns_400(client, admin_headers, seeded):
    created = await _create_key(client, admin_headers, seeded)
    payload = {
        "api_key_id": created["id"],
        "api_key_role_id": seeded["api_key_role"].id,
    }
    first = await client.post(
        "/api/v1/admin/api-keys/assign-role", json=payload, headers=admin_headers
    )
    assert first.status_code == 200

    second = await client.post(
        "/api/v1/admin/api-keys/assign-role", json=payload, headers=admin_headers
    )
    assert second.status_code == 400
    assert second.json()["detail"] == "This role is already linked to this key."


async def test_assign_role_to_unknown_key_returns_404(client, admin_headers, seeded):
    response = await client.post(
        "/api/v1/admin/api-keys/assign-role",
        json={"api_key_id": 9999, "api_key_role_id": seeded["api_key_role"].id},
        headers=admin_headers,
    )
    assert response.status_code == 404


async def test_delete_api_key(client, admin_headers, seeded):
    created = await _create_key(client, admin_headers, seeded)

    deleted = await client.delete(
        f"/api/v1/admin/api-keys/{created['id']}", headers=admin_headers
    )
    assert deleted.status_code == 200
    assert deleted.json()["data"] == created["id"]

    missing = await client.get(
        f"/api/v1/admin/api-keys/{created['id']}", headers=admin_headers
    )
    assert missing.status_code == 404


async def test_create_api_key_for_unknown_user_returns_404(client, admin_headers, seeded):
    response = await client.post(
        "/api/v1/admin/api-keys/",
        json={"user_id": 9999, "name": "Ghost Key", "expiry": "1m"},
        headers=admin_headers,
    )
    assert response.status_code == 404
