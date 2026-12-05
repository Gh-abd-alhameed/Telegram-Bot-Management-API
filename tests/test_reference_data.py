"""Reference data and RBAC relationship endpoints.

Scopes, departments, categories, roles, permissions and the three association
endpoints (user <-> role, role <-> permission, api-key-role <-> permission).
"""

import pytest
from sqlalchemy import select

from models.reference import (
    Permission,
    Role,
    role_permissions,
    user_roles,
)


# ------------------------------------------------------------- scopes -----
async def test_scope_crud(client, admin_headers, seeded):
    created = await client.post(
        "/api/v1/admin/scopes/",
        json={"code": "OPS", "name": "Operations"},
        headers=admin_headers,
    )
    assert created.status_code == 200, created.text
    scope = created.json()["data"]
    assert scope["code"] == "OPS"

    fetched = await client.get(
        f"/api/v1/admin/scopes/{scope['id']}", headers=admin_headers
    )
    assert fetched.status_code == 200

    by_code = await client.get("/api/v1/admin/scopes/code/OPS", headers=admin_headers)
    assert by_code.status_code == 200
    assert by_code.json()["data"]["id"] == scope["id"]

    updated = await client.put(
        "/api/v1/admin/scopes/",
        json={"id": scope["id"], "code": "OPS", "name": "Operations Team"},
        headers=admin_headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["name"] == "Operations Team"

    deleted = await client.delete(
        f"/api/v1/admin/scopes/{scope['id']}", headers=admin_headers
    )
    assert deleted.status_code == 200


async def test_duplicate_scope_code_returns_400(client, admin_headers, seeded):
    response = await client.post(
        "/api/v1/admin/scopes/",
        json={"code": "general", "name": "Duplicate General"},
        headers=admin_headers,
    )
    assert response.status_code == 400


async def test_delete_scope_in_use_returns_400(client, admin_headers, seeded):
    """A scope that still has users must not produce a 500."""
    response = await client.delete(
        f"/api/v1/admin/scopes/{seeded['scope'].id}", headers=admin_headers
    )
    assert response.status_code == 400, response.text
    assert "referenced" in response.json()["detail"].lower()


async def test_get_unknown_scope_returns_404(client, admin_headers, seeded):
    response = await client.get("/api/v1/admin/scopes/9999", headers=admin_headers)
    assert response.status_code == 404


# --------------------------------------------------------- departments ----
async def test_department_crud(client, admin_headers, seeded):
    created = await client.post(
        "/api/v1/admin/departments/",
        json={"code": "HR", "name": "Human Resources", "note": "hr team"},
        headers=admin_headers,
    )
    assert created.status_code == 200, created.text
    department = created.json()["data"]
    assert department["code"] == "HR"

    fetched = await client.get(
        f"/api/v1/admin/departments/{department['id']}", headers=admin_headers
    )
    assert fetched.status_code == 200

    by_code = await client.get(
        "/api/v1/admin/departments/code/HR", headers=admin_headers
    )
    assert by_code.status_code == 200

    updated = await client.put(
        "/api/v1/admin/departments/",
        json={
            "id": department["id"],
            "code": "HR",
            "name": "Human Resources Dept",
            "note": "updated",
        },
        headers=admin_headers,
    )
    assert updated.status_code == 200, updated.text

    deleted = await client.delete(
        f"/api/v1/admin/departments/{department['id']}", headers=admin_headers
    )
    assert deleted.status_code == 200


async def test_department_without_note_is_accepted(client, admin_headers, seeded):
    """`note` is nullable in the database and must be optional in the API."""
    created = await client.post(
        "/api/v1/admin/departments/",
        json={"code": "OPS", "name": "Operations"},
        headers=admin_headers,
    )
    assert created.status_code == 200, created.text
    assert created.json()["data"]["note"] is None

    listing = await client.get("/api/v1/admin/departments/", headers=admin_headers)
    assert listing.status_code == 200, listing.text


async def test_delete_department_in_use_returns_400(client, admin_headers, seeded):
    response = await client.delete(
        f"/api/v1/admin/departments/{seeded['department'].id}", headers=admin_headers
    )
    assert response.status_code == 400, response.text


# ---------------------------------------------------------- categories ----
async def test_category_crud(client, admin_headers, seeded):
    created = await client.post(
        "/api/v1/admin/categories/",
        json={"name": "Medical"},
        headers=admin_headers,
    )
    assert created.status_code == 200, created.text
    category = created.json()["data"]
    assert category["name"] == "Medical"

    fetched = await client.get(
        f"/api/v1/admin/categories/{category['id']}", headers=admin_headers
    )
    assert fetched.status_code == 200

    updated = await client.put(
        "/api/v1/admin/categories/",
        json={"id": category["id"], "name": "Medical Records"},
        headers=admin_headers,
    )
    assert updated.status_code == 200, updated.text

    deleted = await client.delete(
        f"/api/v1/admin/categories/{category['id']}", headers=admin_headers
    )
    assert deleted.status_code == 200


async def test_category_pagination(client, admin_headers, seeded):
    listing = await client.get("/api/v1/admin/categories/", headers=admin_headers)
    assert listing.status_code == 200
    data = listing.json()["data"]
    assert data["total_count"] == 1
    assert data["page"] == 1
    assert data["limit"] == 10
    assert data["total_pages"] == 1


# -------------------------------------------------------------- roles -----
async def test_role_crud(client, admin_headers, seeded):
    created = await client.post(
        "/api/v1/admin/role/",
        json={"role_key": "AUDITOR", "role_name": "Auditor"},
        headers=admin_headers,
    )
    assert created.status_code == 200, created.text
    role = created.json()["data"]
    assert role["role_key"] == "AUDITOR"

    fetched = await client.get(f"/api/v1/admin/role/{role['id']}", headers=admin_headers)
    assert fetched.status_code == 200

    by_key = await client.get(
        "/api/v1/admin/role/key/AUDITOR", headers=admin_headers
    )
    assert by_key.status_code == 200

    permissions = await client.get(
        f"/api/v1/admin/role/{role['id']}/permissions", headers=admin_headers
    )
    assert permissions.status_code == 200
    assert permissions.json()["data"]["permissions"] == []

    deleted = await client.delete(
        f"/api/v1/admin/role/{role['id']}", headers=admin_headers
    )
    assert deleted.status_code == 200


async def test_duplicate_role_key_returns_400(client, admin_headers, seeded):
    response = await client.post(
        "/api/v1/admin/role/",
        json={"role_key": "SUPER_ADMIN", "role_name": "Copy"},
        headers=admin_headers,
    )
    assert response.status_code == 400


# --------------------------------------------------------- permissions ----
async def test_permissions_are_read_only(client, admin_headers, seeded):
    """The catalog is seed-managed: reads work, writes do not exist."""
    listing = await client.get(
        "/api/v1/admin/permission/", headers=admin_headers
    )
    assert listing.status_code == 200

    fetched = await client.get(
        "/api/v1/admin/permission/code/user_view", headers=admin_headers
    )
    assert fetched.status_code == 200
    assert fetched.json()["data"]["backend_code"] == "user_view"

    created = await client.post(
        "/api/v1/admin/permission/",
        json={
            "group_name": "report",
            "display_name": "Report Export",
            "backend_code": "report_export",
        },
        headers=admin_headers,
    )
    assert created.status_code == 405

    deleted = await client.delete(
        "/api/v1/admin/permission/1", headers=admin_headers
    )
    assert deleted.status_code == 405


async def test_permission_write_codes_are_not_in_the_catalog(seeded):
    """A permission that no route can use must not exist in the catalog."""
    codes = set(seeded["permissions"])
    assert "permission_create" not in codes
    assert "permission_delete" not in codes


# ------------------------------------------------- role <-> permission ----
async def test_assign_permission_to_role_and_remove_it(
    client, admin_headers, seeded, db_session
):
    permission = seeded["permissions"]["scope_view"]
    role = seeded["limited_role"]

    assigned = await client.post(
        "/api/v1/admin/role-permissions/assign",
        json={"role_id": role.id, "permission_id": permission.id},
        headers=admin_headers,
    )
    assert assigned.status_code == 200, assigned.text

    linked = (
        await db_session.execute(
            select(role_permissions).where(
                role_permissions.c.role_id == role.id,
                role_permissions.c.permission_id == permission.id,
            )
        )
    ).scalar_one_or_none()
    assert linked is not None

    removed = await client.delete(
        f"/api/v1/admin/role-permissions/role/{role.id}/perm/{permission.id}",
        headers=admin_headers,
    )
    assert removed.status_code == 200, removed.text

    linked = (
        await db_session.execute(
            select(role_permissions).where(
                role_permissions.c.role_id == role.id,
                role_permissions.c.permission_id == permission.id,
            )
        )
    ).scalar_one_or_none()
    assert linked is None


async def test_assign_same_permission_twice_returns_400(
    client, admin_headers, seeded
):
    permission = seeded["permissions"]["scope_view"]
    role = seeded["limited_role"]
    payload = {"role_id": role.id, "permission_id": permission.id}

    first = await client.post(
        "/api/v1/admin/role-permissions/assign", json=payload, headers=admin_headers
    )
    assert first.status_code == 200

    second = await client.post(
        "/api/v1/admin/role-permissions/assign", json=payload, headers=admin_headers
    )
    assert second.status_code == 400


async def test_remove_permission_that_is_not_assigned_returns_404(
    client, admin_headers, seeded
):
    response = await client.delete(
        f"/api/v1/admin/role-permissions/role/{seeded['limited_role'].id}"
        f"/perm/{seeded['permissions']['user_delete'].id}",
        headers=admin_headers,
    )
    assert response.status_code == 404


# --------------------------------------------------------- user <-> role ---
async def test_assign_role_to_user_and_remove_it(
    client, admin_headers, seeded, db_session
):
    role = seeded["limited_role"]
    user = seeded["regular"]

    assigned = await client.post(
        "/api/v1/admin/user-roles/assign",
        json={"user_id": user.id, "role_id": role.id},
        headers=admin_headers,
    )
    assert assigned.status_code == 200, assigned.text

    linked = (
        await db_session.execute(
            select(user_roles).where(
                user_roles.c.user_id == user.id,
                user_roles.c.role_id == role.id,
            )
        )
    ).scalar_one_or_none()
    assert linked is not None

    removed = await client.delete(
        f"/api/v1/admin/user-roles/role/{role.id}/user/{user.id}",
        headers=admin_headers,
    )
    assert removed.status_code == 200, removed.text

    linked = (
        await db_session.execute(
            select(user_roles).where(
                user_roles.c.user_id == user.id,
                user_roles.c.role_id == role.id,
            )
        )
    ).scalar_one_or_none()
    assert linked is None


async def test_assign_same_role_twice_returns_400(client, admin_headers, seeded):
    payload = {"user_id": seeded["regular"].id, "role_id": seeded["limited_role"].id}
    first = await client.post(
        "/api/v1/admin/user-roles/assign", json=payload, headers=admin_headers
    )
    assert first.status_code == 200
    second = await client.post(
        "/api/v1/admin/user-roles/assign", json=payload, headers=admin_headers
    )
    assert second.status_code == 400


async def test_assign_role_to_unknown_user_returns_404(client, admin_headers, seeded):
    response = await client.post(
        "/api/v1/admin/user-roles/assign",
        json={"user_id": 9999, "role_id": seeded["user_role"].id},
        headers=admin_headers,
    )
    assert response.status_code == 404


async def test_an_admin_only_role_cannot_be_assigned_to_a_user(
    client, admin_headers, seeded
):
    """A role that applies to admins only is refused by the user panel."""
    response = await client.post(
        "/api/v1/admin/user-roles/assign",
        json={"user_id": seeded["regular"].id, "role_id": seeded["admin_role"].id},
        headers=admin_headers,
    )
    assert response.status_code == 400
    assert "cannot be assigned to a user" in response.json()["detail"]


# ------------------------------------------ api key role <-> permission ----
async def test_api_key_role_crud_and_permission_assignment(
    client, admin_headers, seeded, db_session
):
    created = await client.post(
        "/api/v1/admin/api-key-roles/",
        json={"role_key": "REPORTER", "role_name": "Reporter"},
        headers=admin_headers,
    )
    assert created.status_code == 200, created.text
    api_key_role = created.json()["data"]
    assert api_key_role["role_key"] == "REPORTER"

    fetched = await client.get(
        f"/api/v1/admin/api-key-roles/{api_key_role['id']}", headers=admin_headers
    )
    assert fetched.status_code == 200

    updated = await client.put(
        "/api/v1/admin/api-key-roles/",
        json={
            "id": api_key_role["id"],
            "role_key": "REPORTER",
            "role_name": "Reporting Service",
        },
        headers=admin_headers,
    )
    assert updated.status_code == 200, updated.text

    permission = seeded["permissions"]["user_view"]
    assigned = await client.post(
        "/api/v1/admin/api-key-role-permissions/assign",
        json={
            "api_key_role_id": api_key_role["id"],
            "permission_id": permission.id,
        },
        headers=admin_headers,
    )
    assert assigned.status_code == 200, assigned.text

    removed = await client.delete(
        f"/api/v1/admin/api-key-role-permissions/role/{api_key_role['id']}"
        f"/perm/{permission.id}",
        headers=admin_headers,
    )
    assert removed.status_code == 200, removed.text

    deleted = await client.delete(
        f"/api/v1/admin/api-key-roles/{api_key_role['id']}", headers=admin_headers
    )
    assert deleted.status_code == 200


async def test_api_key_role_permission_duplicate_returns_400(
    client, admin_headers, seeded
):
    permission = seeded["permissions"]["user_view"]
    payload = {
        "api_key_role_id": seeded["api_key_role"].id,
        "permission_id": permission.id,
    }
    first = await client.post(
        "/api/v1/admin/api-key-role-permissions/assign",
        json=payload,
        headers=admin_headers,
    )
    assert first.status_code == 200
    second = await client.post(
        "/api/v1/admin/api-key-role-permissions/assign",
        json=payload,
        headers=admin_headers,
    )
    assert second.status_code == 400
