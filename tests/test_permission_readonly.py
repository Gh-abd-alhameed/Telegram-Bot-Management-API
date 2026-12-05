"""The permissions table is read-only through the API.

Rows come from ``core.permissions`` through the startup seed only, so the
create/delete endpoints and their codes were removed. Reads stay available.
"""

from sqlalchemy import select

from models.reference import Permission

PERMISSIONS = "/api/v1/admin/permission"


async def test_the_catalog_can_be_listed(client, admin_headers):
    response = await client.get(f"{PERMISSIONS}/", headers=admin_headers)
    assert response.status_code == 200

    body = response.json()["data"]
    assert body["total_count"] > 0
    assert body["items"]


async def test_a_permission_can_be_read_by_id_and_code(client, admin_headers):
    listing = await client.get(f"{PERMISSIONS}/", headers=admin_headers)
    first = listing.json()["data"]["items"][0]

    by_id = await client.get(
        f"{PERMISSIONS}/{first['id']}", headers=admin_headers
    )
    assert by_id.status_code == 200
    assert by_id.json()["data"]["backend_code"] == first["backend_code"]

    by_code = await client.get(
        f"{PERMISSIONS}/code/{first['backend_code']}", headers=admin_headers
    )
    assert by_code.status_code == 200
    assert by_code.json()["data"]["id"] == first["id"]


async def test_every_write_method_is_gone(client, admin_headers):
    create = await client.post(
        f"{PERMISSIONS}/",
        json={
            "group_name": "custom",
            "display_name": "Custom",
            "backend_code": "custom_code",
        },
        headers=admin_headers,
    )
    assert create.status_code == 405

    delete = await client.delete(f"{PERMISSIONS}/1", headers=admin_headers)
    assert delete.status_code == 405

    update_put = await client.put(
        f"{PERMISSIONS}/", json={"id": 1}, headers=admin_headers
    )
    assert update_put.status_code == 405

    update_patch = await client.patch(
        f"{PERMISSIONS}/", json={"id": 1}, headers=admin_headers
    )
    assert update_patch.status_code == 405


async def test_open_api_documents_only_the_read_routes(client):
    schema = (await client.get("/openapi.json")).json()
    paths = schema["paths"][f"{PERMISSIONS}/"]

    assert "get" in paths
    assert "post" not in paths
    assert "put" not in paths
    assert "patch" not in paths

    item_paths = [
        path for path in schema["paths"] if path.startswith(f"{PERMISSIONS}/{{")
    ]
    for path in item_paths:
        assert "delete" not in schema["paths"][path]


async def test_the_retired_write_codes_are_absent(seeded, db_session):
    assert "permission_create" not in seeded["permissions"]
    assert "permission_delete" not in seeded["permissions"]

    rows = (
        await db_session.scalars(
            select(Permission.backend_code).where(
                Permission.backend_code.in_(
                    ["permission_create", "permission_delete"]
                )
            )
        )
    ).all()
    assert rows == []


async def test_display_names_are_readable(client, admin_headers):
    by_code = await client.get(
        f"{PERMISSIONS}/code/ai_server_update", headers=admin_headers
    )
    assert by_code.status_code == 200
    assert by_code.json()["data"]["display_name"] == "AI Server Update"

    by_code = await client.get(
        f"{PERMISSIONS}/code/api_key_role_assign", headers=admin_headers
    )
    assert by_code.status_code == 200
    assert by_code.json()["data"]["display_name"] == "API Key Role Assign"
