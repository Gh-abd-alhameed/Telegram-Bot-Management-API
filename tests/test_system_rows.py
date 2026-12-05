"""System rows: the flags the seed owns and the API cannot touch.

* ``is_system`` is accepted from no request body at all (``extra="forbid"``).
* A system row is frozen: update, delete, link and unlink answer 403.
* The system administrator is the one exception, and only for its own name,
  email and password.
"""

import pytest
from sqlalchemy import select

from helper.utils import get_password_hash, verify_password
from models.reference import (
    Admin,
    ApiKey,
    ApiKeyRole,
    Role,
    User,
    admin_roles,
    api_key_roles_assoc,
    user_roles,
)
from tests.conftest import ADMIN_PASSWORD, _token_for

ADMINS = "/api/v1/admin/admins"
USERS = "/api/v1/admin/users"
ROLES = "/api/v1/admin/role"
USER_ROLES = "/api/v1/admin/user-roles"
ADMIN_ROLES = "/api/v1/admin/admin-roles"
ROLE_PERMISSIONS = "/api/v1/admin/role-permissions"
API_KEYS = "/api/v1/admin/api-keys"
API_KEY_ROLES = "/api/v1/admin/api-key-roles"
API_KEY_ROLE_PERMISSIONS = "/api/v1/admin/api-key-role-permissions"


def _headers(principal):
    return {"Authorization": f"Bearer {_token_for(principal)}"}


async def _make_system_admin(db_session, seeded, username="systemaccount"):
    admin = Admin(
        name="System Account",
        username=username,
        email=f"{username}@example.com",
        password=get_password_hash(ADMIN_PASSWORD),
        is_headquarter=True,
        is_active=True,
        is_system=True,
        is_protected=True,
    )
    db_session.add(admin)
    await db_session.flush()
    # Give the system account the full permission set of the fixture role so
    # it can reach the guarded routes.
    await db_session.execute(
        admin_roles.insert().values(
            admin_id=admin.id, role_id=seeded["admin_role"].id
        )
    )
    await db_session.commit()
    return admin


async def _make_system_role(db_session, key="SYSTEM_ROLE"):
    role = Role(
        role_key=key,
        role_name="System Role",
        applies_to="both",
        is_system=True,
        is_protected=True,
    )
    db_session.add(role)
    await db_session.commit()
    return role


async def _make_system_api_key_role(db_session, key="SYSTEM_API_ROLE"):
    role = ApiKeyRole(
        role_key=key,
        role_name="System API Role",
        is_system=True,
        is_protected=True,
    )
    db_session.add(role)
    await db_session.commit()
    return role


async def _make_protected_admin(db_session, seeded, username="protectedadmin"):
    admin = Admin(
        name="Protected Admin",
        username=username,
        email=f"{username}@example.com",
        password=get_password_hash(ADMIN_PASSWORD),
        is_headquarter=True,
        is_active=True,
        is_protected=True,
    )
    db_session.add(admin)
    await db_session.flush()
    await db_session.execute(
        admin_roles.insert().values(
            admin_id=admin.id, role_id=seeded["admin_role"].id
        )
    )
    await db_session.commit()
    return admin


# ------------------------------------------------------ schema rejection ---
_WRITE_PAYLOADS_WITH_IS_SYSTEM = [
    (
        "POST",
        USERS + "/",
        {
            "name": "Rejected User",
            "username": "rejecteduser",
            "email": "rejected@example.com",
            "password": "Strong@123",
            "department_id": 1,
            "scope_id": 1,
        },
    ),
    (
        "POST",
        ADMINS + "/",
        {
            "name": "Rejected Admin",
            "username": "rejectedadmin",
            "email": "rejectedadmin@example.com",
            "password": "Strong@123",
        },
    ),
    (
        "PATCH",
        ADMINS + "/",
        {
            "id": 1,
            "name": "Rejected Admin",
            "email": "rejectedadmin@example.com",
            "department_id": None,
            "scope_id": None,
            "is_headquarter": False,
            "is_active": True,
        },
    ),
    (
        "POST",
        ROLES + "/",
        {"role_key": "REJECTED_ROLE", "role_name": "Rejected Role"},
    ),
    (
        "POST",
        API_KEY_ROLES + "/",
        {"role_key": "REJECTED_API", "role_name": "Rejected API Role"},
    ),
    (
        "POST",
        "/api/v1/admin/scopes/",
        {"name": "Rejected", "code": "rejected_scope"},
    ),
    (
        "POST",
        "/api/v1/admin/departments/",
        {"name": "Rejected", "code": "rejected_department"},
    ),
    (
        "POST",
        "/api/v1/admin/categories/",
        {"name": "Rejected Category"},
    ),
    (
        "POST",
        API_KEYS + "/",
        {"user_id": 1, "name": "Rejected Key", "expiry": "1m"},
    ),
    (
        "POST",
        "/api/v1/admin/ai-servers/",
        {
            "name": "Rejected Server",
            "provider_type": "openai_compatible",
            "base_url": "http://localhost:8000/v1",
            "timeout_seconds": 60,
            "priority": 1,
        },
    ),
    (
        "POST",
        "/api/v1/admin/ai-models/",
        {
            "model_identifier": "rejected-model",
            "backend_model_name": "rejected-model",
            "server_id": 1,
        },
    ),
    (
        "POST",
        "/api/v1/admin/ai-datasets/",
        {
            "data_source_type": "news",
            "source": "unit-test",
            "source_url_or_path": "https://example.com/rejected",
            "title": "Rejected Dataset",
            "content": "Rejected content",
            "doc_type": "text file",
            "scope_id": 1,
            "department_id": 1,
            "department_ids": [1],
            "scope_ids": [1],
        },
    ),
    (
        "POST",
        "/api/v1/admin/telegram-bots/",
        {"name": "Rejected Bot", "bot_token": "123456:REJECTEDTOKEN"},
    ),
]


@pytest.mark.parametrize("method,path,payload", _WRITE_PAYLOADS_WITH_IS_SYSTEM)
async def test_is_system_is_rejected_by_every_write_schema(
    client, admin_headers, seeded, method, path, payload
):
    body = {**payload, "is_system": True}
    response = await client.request(
        method, path, json=body, headers=admin_headers
    )

    assert response.status_code == 422, response.text
    errors = response.json()["detail"]
    assert any(
        error["type"] == "extra_forbidden" and "is_system" in error["loc"]
        for error in errors
    ), errors


# ------------------------------------------------------------ frozen rows ---
async def test_a_system_role_cannot_be_deleted(client, admin_headers, db_session):
    role = await _make_system_role(db_session, key="FROZEN_ROLE")

    response = await client.delete(f"{ROLES}/{role.id}", headers=admin_headers)
    assert response.status_code == 403, response.text

    assert await db_session.get(Role, role.id) is not None


async def test_a_system_role_cannot_be_granted_or_revoked(
    client, admin_headers, seeded, db_session
):
    role = await _make_system_role(db_session, key="FROZEN_ROLE")
    user = seeded["regular"]
    admin = seeded["admin"]

    granted_user = await client.post(
        f"{USER_ROLES}/assign",
        json={"user_id": user.id, "role_id": role.id},
        headers=admin_headers,
    )
    assert granted_user.status_code == 403, granted_user.text

    revoked_user = await client.delete(
        f"{USER_ROLES}/role/{role.id}/user/{user.id}",
        headers=admin_headers,
    )
    assert revoked_user.status_code == 403, revoked_user.text

    granted_admin = await client.post(
        f"{ADMIN_ROLES}/assign",
        json={"admin_id": admin.id, "role_id": role.id},
        headers=admin_headers,
    )
    assert granted_admin.status_code == 403, granted_admin.text

    revoked_admin = await client.delete(
        f"{ADMIN_ROLES}/role/{role.id}/admin/{admin.id}",
        headers=admin_headers,
    )
    assert revoked_admin.status_code == 403, revoked_admin.text

    # No link was written by any of the refused calls.
    assert (
        await db_session.execute(
            select(user_roles).where(
                user_roles.c.user_id == user.id,
                user_roles.c.role_id == role.id,
            )
        )
    ).first() is None
    assert (
        await db_session.execute(
            select(admin_roles).where(
                admin_roles.c.admin_id == admin.id,
                admin_roles.c.role_id == role.id,
            )
        )
    ).first() is None


async def test_the_permissions_of_a_system_role_are_frozen(
    client, admin_headers, seeded, db_session
):
    role = await _make_system_role(db_session, key="FROZEN_ROLE")
    permission = seeded["permissions"]["scope_view"]

    linked = await client.post(
        f"{ROLE_PERMISSIONS}/assign",
        json={"role_id": role.id, "permission_id": permission.id},
        headers=admin_headers,
    )
    assert linked.status_code == 403, linked.text

    unlinked = await client.delete(
        f"{ROLE_PERMISSIONS}/role/{role.id}/perm/{permission.id}",
        headers=admin_headers,
    )
    assert unlinked.status_code == 403, unlinked.text


async def test_a_system_api_key_role_is_frozen(
    client, admin_headers, seeded, db_session
):
    role = await _make_system_api_key_role(db_session)
    permission = seeded["permissions"]["api_key_view"]

    linked = await client.post(
        f"{API_KEY_ROLE_PERMISSIONS}/assign",
        json={"api_key_role_id": role.id, "permission_id": permission.id},
        headers=admin_headers,
    )
    assert linked.status_code == 403, linked.text

    unlinked = await client.delete(
        f"{API_KEY_ROLE_PERMISSIONS}/role/{role.id}/perm/{permission.id}",
        headers=admin_headers,
    )
    assert unlinked.status_code == 403, unlinked.text

    deleted = await client.delete(
        f"{API_KEY_ROLES}/{role.id}", headers=admin_headers
    )
    assert deleted.status_code == 403, deleted.text


async def test_a_system_admin_cannot_be_changed_by_another_admin(
    client, admin_headers, seeded, db_session
):
    system_admin = await _make_system_admin(db_session, seeded)

    updated = await client.patch(
        f"{ADMINS}/",
        json={
            "id": system_admin.id,
            "name": "Hijacked",
            "email": system_admin.email,
            "department_id": None,
            "scope_id": None,
            "is_headquarter": True,
            "is_active": True,
        },
        headers=admin_headers,
    )
    assert updated.status_code == 403, updated.text

    password = await client.patch(
        f"{ADMINS}/password",
        json={
            "id": system_admin.id,
            "new_password": "Changed@12345",
            "confirm_password": "Changed@12345",
        },
        headers=admin_headers,
    )
    assert password.status_code == 403, password.text

    deleted = await client.delete(
        f"{ADMINS}/{system_admin.id}", headers=admin_headers
    )
    assert deleted.status_code == 403, deleted.text

    stored = await db_session.get(Admin, system_admin.id)
    await db_session.refresh(stored)
    assert stored is not None
    assert stored.name == "System Account"
    assert verify_password(ADMIN_PASSWORD, stored.password)


async def test_the_system_admin_can_update_its_own_name_and_email(
    client, seeded, db_session
):
    system_admin = await _make_system_admin(db_session, seeded)
    headers = _headers(system_admin)

    response = await client.patch(
        f"{ADMINS}/",
        json={
            "id": system_admin.id,
            "name": "Renamed System Account",
            "email": system_admin.email,
            "department_id": None,
            "scope_id": None,
            "is_headquarter": True,
            "is_active": True,
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text

    stored = await db_session.get(Admin, system_admin.id)
    await db_session.refresh(stored)
    assert stored.name == "Renamed System Account"


async def test_the_system_admin_cannot_change_other_fields_on_itself(
    client, seeded, db_session
):
    system_admin = await _make_system_admin(db_session, seeded)
    headers = _headers(system_admin)

    for body in (
        {
            "id": system_admin.id,
            "name": system_admin.name,
            "email": system_admin.email,
            "department_id": None,
            "scope_id": None,
            "is_headquarter": True,
            "is_active": False,
        },
        {
            "id": system_admin.id,
            "name": system_admin.name,
            "email": system_admin.email,
            "department_id": None,
            "scope_id": None,
            "is_headquarter": False,
            "is_active": True,
        },
    ):
        response = await client.patch(f"{ADMINS}/", json=body, headers=headers)
        assert response.status_code == 403, response.text

    # The username is not even a field of the update schema.
    username = await client.patch(
        f"{ADMINS}/",
        json={
            "id": system_admin.id,
            "name": system_admin.name,
            "email": system_admin.email,
            "username": "new-username",
            "is_headquarter": True,
            "is_active": True,
        },
        headers=headers,
    )
    assert username.status_code == 422, username.text


async def test_the_system_admin_password_change_verifies_the_old_password(
    client, seeded, db_session
):
    system_admin = await _make_system_admin(db_session, seeded)
    headers = _headers(system_admin)

    missing = await client.patch(
        f"{ADMINS}/password",
        json={
            "id": system_admin.id,
            "new_password": "Changed@12345",
            "confirm_password": "Changed@12345",
        },
        headers=headers,
    )
    assert missing.status_code == 400, missing.text

    wrong = await client.patch(
        f"{ADMINS}/password",
        json={
            "id": system_admin.id,
            "old_password": "Wrong@12345",
            "new_password": "Changed@12345",
            "confirm_password": "Changed@12345",
        },
        headers=headers,
    )
    assert wrong.status_code == 400, wrong.text

    changed = await client.patch(
        f"{ADMINS}/password",
        json={
            "id": system_admin.id,
            "old_password": ADMIN_PASSWORD,
            "new_password": "Changed@12345",
            "confirm_password": "Changed@12345",
        },
        headers=headers,
    )
    assert changed.status_code == 200, changed.text

    stored = await db_session.get(Admin, system_admin.id)
    await db_session.refresh(stored)
    assert verify_password("Changed@12345", stored.password)


async def test_the_system_admin_cannot_change_its_own_roles(
    client, seeded, db_session
):
    system_admin = await _make_system_admin(db_session, seeded)
    headers = _headers(system_admin)
    role = seeded["limited_role"]

    response = await client.post(
        f"{ADMIN_ROLES}/assign",
        json={"admin_id": system_admin.id, "role_id": role.id},
        headers=headers,
    )
    assert response.status_code == 403, response.text

    revoked = await client.delete(
        f"{ADMIN_ROLES}/role/{seeded['admin_role'].id}/admin/{system_admin.id}",
        headers=headers,
    )
    assert revoked.status_code == 403, revoked.text


# ---------------------------------------------------------- protected rows ---
async def test_a_protected_admin_answers_to_the_system_account_only(
    client, admin_headers, seeded, db_session
):
    protected = await _make_protected_admin(db_session, seeded)

    response = await client.patch(
        f"{ADMINS}/",
        json={
            "id": protected.id,
            "name": "Changed",
            "email": protected.email,
            "department_id": None,
            "scope_id": None,
            "is_headquarter": True,
            "is_active": True,
        },
        headers=admin_headers,
    )
    assert response.status_code == 403, response.text

    deleted = await client.delete(
        f"{ADMINS}/{protected.id}", headers=admin_headers
    )
    assert deleted.status_code == 403, deleted.text


async def test_a_protected_api_key_is_frozen(
    client, admin_headers, seeded, db_session
):
    key = ApiKey(
        user_id=seeded["regular"].id,
        name="Protected Key",
        key_hash="a" * 64,
        is_protected=True,
    )
    role = ApiKeyRole(role_key="PLAIN_API_ROLE", role_name="Plain API Role")
    db_session.add_all([key, role])
    await db_session.commit()

    linked = await client.post(
        f"{API_KEYS}/assign-role",
        json={"api_key_id": key.id, "api_key_role_id": role.id},
        headers=admin_headers,
    )
    assert linked.status_code == 403, linked.text

    deleted = await client.delete(f"{API_KEYS}/{key.id}", headers=admin_headers)
    assert deleted.status_code == 403, deleted.text

    assert await db_session.get(ApiKey, key.id) is not None
    assert (
        await db_session.execute(
            select(api_key_roles_assoc).where(
                api_key_roles_assoc.c.api_key_id == key.id
            )
        )
    ).first() is None
