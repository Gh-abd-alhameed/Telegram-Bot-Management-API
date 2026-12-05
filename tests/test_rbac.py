"""RBAC tests: every protected route must enforce identity, layer and permission.

The table below mirrors the route inventory documented in
`project-specific/current-app/reference/PERMISSION_REFERENCE.md`
and was verified against the router definitions in `api/v1/`.
"""

import pytest

# (method, path, required permission code, json body or None)
PROTECTED_ROUTES = [
    # --- users -------------------------------------------------------------
    ("GET", "/api/v1/admin/users/", "user_view", None),
    ("GET", "/api/v1/admin/users/1", "user_view", None),
    ("GET", "/api/v1/admin/users/email/admin@example.com", "user_view", None),
    ("GET", "/api/v1/admin/users/username/adminuser", "user_view", None),
    (
        "POST",
        "/api/v1/admin/users/",
        "user_create",
        {
            "name": "New Person",
            "username": "newperson",
            "email": "new@example.com",
            "password": "Strong@123",
            "department_id": 1,
            "scope_id": 1,
        },
    ),
    (
        "PATCH",
        "/api/v1/admin/users/",
        "user_update",
        {
            "id": 1,
            "name": "Admin User",
            "email": "admin@example.com",
            "department_id": 1,
            "scope_id": 1,
        },
    ),
    (
        "PATCH",
        "/api/v1/admin/users/password",
        "user_password_update",
        {
            "id": 1,
            "new_password": "NewPass@123",
            "confirm_password": "NewPass@123",
        },
    ),
    ("DELETE", "/api/v1/admin/users/999", "user_delete", None),
    # --- user roles --------------------------------------------------------
    (
        "DELETE",
        "/api/v1/admin/user-roles/role/1/user/1",
        "user_role_delete",
        None,
    ),
    (
        "POST",
        "/api/v1/admin/user-roles/assign",
        "user_role_assign",
        {"user_id": 1, "role_id": 1},
    ),
    # --- roles -------------------------------------------------------------
    ("GET", "/api/v1/admin/role/", "role_view", None),
    ("GET", "/api/v1/admin/role/1", "role_view", None),
    ("GET", "/api/v1/admin/role/key/SUPER_ADMIN", "role_view", None),
    ("GET", "/api/v1/admin/role/1/permissions", "role_view", None),
    (
        "POST",
        "/api/v1/admin/role/",
        "role_create",
        {"role_key": "NEW_ROLE", "role_name": "New Role"},
    ),
    ("DELETE", "/api/v1/admin/role/999", "role_delete", None),
    # --- permissions -------------------------------------------------------
    # The table is read-only through the API (seed-managed), so only the
    # read routes are guarded by a permission code.
    ("GET", "/api/v1/admin/permission/", "permission_view", None),
    ("GET", "/api/v1/admin/permission/1", "permission_view", None),
    ("GET", "/api/v1/admin/permission/code/user_view", "permission_view", None),
    # --- role permissions --------------------------------------------------
    (
        "POST",
        "/api/v1/admin/role-permissions/assign",
        "role_permission_assign",
        {"role_id": 1, "permission_id": 1},
    ),
    (
        "DELETE",
        "/api/v1/admin/role-permissions/role/1/perm/1",
        "role_permission_delete",
        None,
    ),
    # --- scopes ------------------------------------------------------------
    ("GET", "/api/v1/admin/scopes/", "scope_view", None),
    ("GET", "/api/v1/admin/scopes/1", "scope_view", None),
    ("GET", "/api/v1/admin/scopes/code/HQ", "scope_view", None),
    (
        "POST",
        "/api/v1/admin/scopes/",
        "scope_create",
        {"code": "NEW", "name": "New Scope"},
    ),
    (
        "PUT",
        "/api/v1/admin/scopes/",
        "scope_update",
        {"id": 1, "code": "HQ", "name": "Head Quarter"},
    ),
    ("DELETE", "/api/v1/admin/scopes/999", "scope_delete", None),
    # --- departments -------------------------------------------------------
    ("GET", "/api/v1/admin/departments/", "department_view", None),
    ("GET", "/api/v1/admin/departments/1", "department_view", None),
    ("GET", "/api/v1/admin/departments/code/IT", "department_view", None),
    (
        "POST",
        "/api/v1/admin/departments/",
        "department_create",
        {"code": "OPS", "name": "Operations", "note": "ops"},
    ),
    (
        "PUT",
        "/api/v1/admin/departments/",
        "department_update",
        {"id": 1, "code": "IT", "name": "Information Technology", "note": "it"},
    ),
    ("DELETE", "/api/v1/admin/departments/999", "department_delete", None),
    # --- categories --------------------------------------------------------
    ("GET", "/api/v1/admin/categories/", "category_view", None),
    ("GET", "/api/v1/admin/categories/1", "category_view", None),
    ("POST", "/api/v1/admin/categories/", "category_create", {"name": "Docs"}),
    ("PUT", "/api/v1/admin/categories/", "category_update", {"id": 1, "name": "Docs"}),
    ("DELETE", "/api/v1/admin/categories/999", "category_delete", None),
    # --- api keys ----------------------------------------------------------
    ("GET", "/api/v1/admin/api-keys/", "api_key_view", None),
    ("GET", "/api/v1/admin/api-keys/1", "api_key_view", None),
    (
        "POST",
        "/api/v1/admin/api-keys/",
        "api_key_create",
        {"user_id": 1, "name": "Service Key", "expiry": "1m"},
    ),
    ("DELETE", "/api/v1/admin/api-keys/999", "api_key_delete", None),
    (
        "POST",
        "/api/v1/admin/api-keys/assign-role",
        "api_key_role_assign",
        {"api_key_id": 1, "api_key_role_id": 1},
    ),
    # --- api key roles -----------------------------------------------------
    ("GET", "/api/v1/admin/api-key-roles/", "api_key_role_view", None),
    ("GET", "/api/v1/admin/api-key-roles/1", "api_key_role_view", None),
    (
        "POST",
        "/api/v1/admin/api-key-roles/",
        "api_key_role_create",
        {"role_key": "SVC", "role_name": "Service"},
    ),
    (
        "PUT",
        "/api/v1/admin/api-key-roles/",
        "api_key_role_update",
        {"id": 1, "role_key": "SVC", "role_name": "Service"},
    ),
    ("DELETE", "/api/v1/admin/api-key-roles/999", "api_key_role_delete", None),
    # --- api key role permissions -----------------------------------------
    (
        "POST",
        "/api/v1/admin/api-key-role-permissions/assign",
        "api_key_role_permission_assign",
        {"api_key_role_id": 1, "permission_id": 1},
    ),
    (
        "DELETE",
        "/api/v1/admin/api-key-role-permissions/role/1/perm/1",
        "api_key_role_permission_delete",
        None,
    ),
    # --- datasets ----------------------------------------------------------
    ("GET", "/api/v1/admin/ai-datasets/", "dataset_view", None),
    ("GET", "/api/v1/admin/ai-datasets/1", "dataset_view", None),
    (
        "POST",
        "/api/v1/admin/ai-datasets/",
        "dataset_create",
        {
            "data_source_type": "news",
            "source": "src",
            "source_url_or_path": "https://example.com",
            "title": "Title",
            "content": "Content",
            "doc_type": "text file",
            "scope_id": 1,
            "department_id": 1,
            "department_ids": [1],
            "scope_ids": [1],
        },
    ),
    (
        "PUT",
        "/api/v1/admin/ai-datasets/",
        "dataset_update",
        {
            "id": 1,
            "data_source_type": "news",
            "source": "src",
            "source_url_or_path": "https://example.com",
            "title": "Title",
            "content": "Content",
            "doc_type": "text file",
            "scope_id": 1,
            "department_id": 1,
            "department_ids": [1],
            "scope_ids": [1],
        },
    ),
    ("DELETE", "/api/v1/admin/ai-datasets/999", "dataset_delete", None),
    (
        "POST",
        "/api/v1/admin/ai-datasets/1/category/1",
        "dataset_category_assign",
        None,
    ),
    (
        "DELETE",
        "/api/v1/admin/ai-datasets/1/category/1",
        "dataset_category_delete",
        None,
    ),
    # --- ai servers --------------------------------------------------------
    ("GET", "/api/v1/admin/ai-servers/", "ai_server_view", None),
    ("GET", "/api/v1/admin/ai-servers/1", "ai_server_view", None),
    (
        "POST",
        "/api/v1/admin/ai-servers/",
        "ai_server_create",
        {
            "name": "Local vLLM",
            "provider_type": "vllm",
            "base_url": "http://localhost:8000/v1",
        },
    ),
    (
        "PUT",
        "/api/v1/admin/ai-servers/",
        "ai_server_update",
        {
            "id": 1,
            "name": "Local vLLM",
            "provider_type": "vllm",
            "base_url": "http://localhost:8000/v1",
        },
    ),
    (
        "PATCH",
        "/api/v1/admin/ai-servers/",
        "ai_server_update",
        {"id": 1, "api_key": "sk-1234567890abcdef"},
    ),
    ("DELETE", "/api/v1/admin/ai-servers/999", "ai_server_delete", None),
    # --- ai models ---------------------------------------------------------
    ("GET", "/api/v1/admin/ai-models/", "ai_model_view", None),
    ("GET", "/api/v1/admin/ai-models/1", "ai_model_view", None),
    (
        "POST",
        "/api/v1/admin/ai-models/",
        "ai_model_create",
        {
            "model_identifier": "gpt-4o",
            "backend_model_name": "gpt-4o",
            "server_id": 1,
            "model_capability": "chat",
        },
    ),
    (
        "PATCH",
        "/api/v1/admin/ai-models/",
        "ai_model_update",
        {
            "id": 1,
            "model_identifier": "gpt-4o",
            "backend_model_name": "gpt-4o",
            "server_id": 1,
            "model_capability": "chat",
        },
    ),
    ("DELETE", "/api/v1/admin/ai-models/999", "ai_model_delete", None),
    # --- telegram bots -----------------------------------------------------
    ("GET", "/api/v1/admin/telegram-bots/", "telegram_bot_view", None),
    ("GET", "/api/v1/admin/telegram-bots/1", "telegram_bot_view", None),
    (
        "GET",
        "/api/v1/admin/telegram-bots/1/webhook-status",
        "telegram_bot_view",
        None,
    ),
    (
        "POST",
        "/api/v1/admin/telegram-bots/",
        "telegram_bot_create",
        {
            "name": "Main Bot",
            "bot_token": "123456:ABCDEF",
        },
    ),
    (
        "PATCH",
        "/api/v1/admin/telegram-bots/",
        "telegram_bot_update",
        {"id": 1, "name": "Main Bot"},
    ),
    ("DELETE", "/api/v1/admin/telegram-bots/999", "telegram_bot_delete", None),
    # --- telegram chats ----------------------------------------------------
    ("GET", "/api/v1/admin/telegram-chats/", "telegram_chat_view", None),
    ("GET", "/api/v1/admin/telegram-chats/1", "telegram_chat_view", None),
    ("DELETE", "/api/v1/admin/telegram-chats/999", "telegram_chat_delete", None),
]

ROUTE_IDS = [
    pytest.param(method, path, permission, body, id=f"{method} {path}")
    for method, path, permission, body in PROTECTED_ROUTES
]


@pytest.mark.parametrize("method,path,permission,body", ROUTE_IDS)
async def test_protected_route_requires_credentials(
    client, seeded, method, path, permission, body
):
    """No route may be reachable without a token."""
    response = await client.request(method, path, json=body)
    assert response.status_code == 401, (
        f"{method} {path} returned {response.status_code} instead of 401"
    )


@pytest.mark.parametrize("method,path,permission,body", ROUTE_IDS)
async def test_protected_route_rejects_a_user_token(
    client, user_headers, method, path, permission, body
):
    """An end-user token must never pass an admin-only check."""
    response = await client.request(method, path, json=body, headers=user_headers)
    assert response.status_code == 401, (
        f"{method} {path} returned {response.status_code} instead of 401"
    )
    assert "panel" in response.json()["detail"].lower()


@pytest.mark.parametrize("method,path,permission,body", ROUTE_IDS)
async def test_protected_route_requires_the_specific_permission(
    client, no_perm_headers, method, path, permission, body
):
    """An admin without the route's permission code must be rejected.

    `no_perm_headers` belongs to an admin-layer account whose role grants no
    permission at all, so every protected route must answer 403.
    """
    response = await client.request(method, path, json=body, headers=no_perm_headers)
    assert response.status_code == 403, (
        f"{method} {path} returned {response.status_code} instead of 403"
    )
    assert "permission" in response.json()["detail"].lower()


async def test_permission_holder_is_allowed(client, admin_headers, seeded):
    """The same account that holds the permission must succeed."""
    response = await client.get("/api/v1/admin/users/", headers=admin_headers)
    assert response.status_code == 200, response.text


async def test_permission_is_revoked_when_role_is_detached(client, admin_headers, db_session, seeded):
    """Removing the role must immediately remove the granted permissions."""
    from models.reference import admin_roles

    response = await client.get("/api/v1/admin/users/", headers=admin_headers)
    assert response.status_code == 200

    await db_session.execute(
        admin_roles.delete().where(
            admin_roles.c.admin_id == seeded["admin"].id,
            admin_roles.c.role_id == seeded["admin_role"].id,
        )
    )
    await db_session.commit()

    response = await client.get("/api/v1/admin/users/", headers=admin_headers)
    assert response.status_code == 403


async def test_public_routes_do_not_require_credentials(client, seeded):
    """Health check, login and the search stub stay public."""
    for path in ("/", "/api/v1/search/"):
        response = await client.get(path)
        assert response.status_code in (200, 405), path
