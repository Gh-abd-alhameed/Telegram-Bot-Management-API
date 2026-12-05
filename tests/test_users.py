"""Users API: CRUD, pagination, duplicate handling and password handling."""

from sqlalchemy import select

from helper.utils import verify_password
from models.reference import User


async def _create_user(client, admin_headers, **overrides):
    payload = {
        "name": "John Doe",
        "username": "johndoe",
        "email": "john@example.com",
        "password": "Strong@123",
        "department_id": 1,
        "scope_id": 1,
        "is_active": True,
    }
    payload.update(overrides)
    return await client.post(
        "/api/v1/admin/users/", json=payload, headers=admin_headers
    )


async def test_create_user_stores_a_hashed_password(
    client, admin_headers, seeded, db_session
):
    response = await _create_user(client, admin_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == 200
    assert body["data"]["username"] == "johndoe"

    stored = (
        await db_session.execute(
            select(User).where(User.username == "johndoe")
        )
    ).scalar_one()
    assert stored.password != "Strong@123"
    assert verify_password("Strong@123", stored.password)


async def test_create_user_rejects_a_client_supplied_layer(
    client, admin_headers, seeded, db_session
):
    """The layer is the table itself; a client cannot choose it."""
    from models.reference import Admin

    rejected = await _create_user(
        client, admin_headers, role_layer="admin"
    )
    assert rejected.status_code == 422, rejected.text

    # Nothing was written: no user and no dashboard account.
    stored = (
        await db_session.execute(
            select(User).where(User.username == "johndoe")
        )
    ).scalar_one_or_none()
    assert stored is None

    admin_row = (
        await db_session.execute(
            select(Admin).where(Admin.username == "johndoe")
        )
    ).scalar_one_or_none()
    assert admin_row is None


async def test_created_user_is_not_a_dashboard_account(
    client, admin_headers, seeded, db_session
):
    """A dashboard account must not be able to log in as an end user."""
    created = await _create_user(client, admin_headers)
    assert created.status_code == 200, created.text

    login = await client.post(
        "/api/v1/admin/auth/login",
        json={"username": "johndoe", "password": "Strong@123"},
    )
    assert login.status_code == 401


async def test_user_response_never_contains_the_password(client, admin_headers, seeded):
    created = await _create_user(client, admin_headers)
    listing = await client.get("/api/v1/admin/users/", headers=admin_headers)
    assert "password" not in listing.text.lower()
    assert "$2b$" not in listing.text
    assert created.json()["data"].get("password") is None


async def test_duplicate_username_returns_400(client, admin_headers, seeded):
    response = await _create_user(client, admin_headers)
    assert response.status_code == 200
    duplicate = await _create_user(
        client, admin_headers, email="other@example.com"
    )
    assert duplicate.status_code == 400
    assert duplicate.json()["detail"] == "User already registered in the system"


async def test_duplicate_email_returns_400(client, admin_headers, seeded):
    response = await _create_user(client, admin_headers)
    assert response.status_code == 200
    duplicate = await _create_user(
        client, admin_headers, username="otheruser"
    )
    assert duplicate.status_code == 400


async def test_username_of_one_user_and_email_of_another_returns_400(
    client, admin_headers, seeded
):
    """The duplicate check must not blow up with a server error."""
    response = await _create_user(
        client,
        admin_headers,
        username="seededadmin",
        email="seededadmin@example.com",
    )
    assert response.status_code == 200, response.text

    clash = await _create_user(
        client,
        admin_headers,
        username="johndoe",  # belongs to the user created above
        email="user@example.com",  # belongs to the seeded end user
    )
    assert clash.status_code == 400, clash.text


async def test_list_users_pagination(client, admin_headers, seeded):
    for index in range(12):
        await _create_user(
            client,
            admin_headers,
            username=f"pageuser{index}",
            email=f"pageuser{index}@example.com",
        )

    page1 = await client.get("/api/v1/admin/users/?page=1", headers=admin_headers)
    assert page1.status_code == 200
    data = page1.json()["data"]
    assert data["page"] == 1
    assert data["limit"] == 10
    assert data["total_count"] == 13  # 12 created + the 1 seeded end user
    assert data["total_pages"] == 2
    assert len(data["items"]) == 10

    page2 = await client.get("/api/v1/admin/users/?page=2", headers=admin_headers)
    data2 = page2.json()["data"]
    assert data2["page"] == 2
    assert len(data2["items"]) == 3


async def test_get_user_by_id(client, admin_headers, seeded):
    response = await client.get(
        f"/api/v1/admin/users/{seeded['regular'].id}", headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["data"]["username"] == "regularuser"


async def test_get_unknown_user_returns_404(client, admin_headers, seeded):
    response = await client.get("/api/v1/admin/users/9999", headers=admin_headers)
    assert response.status_code == 404


async def test_get_user_by_email_and_username(client, admin_headers, seeded):
    by_email = await client.get(
        "/api/v1/admin/users/email/user@example.com", headers=admin_headers
    )
    assert by_email.status_code == 200
    assert by_email.json()["data"]["username"] == "regularuser"

    by_username = await client.get(
        "/api/v1/admin/users/username/regularuser", headers=admin_headers
    )
    assert by_username.status_code == 200
    assert by_username.json()["data"]["email"] == "user@example.com"


async def test_get_unknown_email_and_username_return_404(client, admin_headers, seeded):
    by_email = await client.get(
        "/api/v1/admin/users/email/nobody@example.com", headers=admin_headers
    )
    assert by_email.status_code == 404

    by_username = await client.get(
        "/api/v1/admin/users/username/nobody", headers=admin_headers
    )
    assert by_username.status_code == 404


async def test_update_user(client, admin_headers, seeded):
    response = await client.patch(
        "/api/v1/admin/users/",
        json={
            "id": seeded["admin"].id,
            "name": "Renamed Admin",
            "email": "admin@example.com",
            "department_id": seeded["department"].id,
            "scope_id": seeded["scope"].id,
            "is_active": True,
        },
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"]["name"] == "Renamed Admin"


async def test_update_user_with_duplicate_email_returns_400(
    client, admin_headers, seeded
):
    await _create_user(client, admin_headers)
    response = await client.patch(
        "/api/v1/admin/users/",
        json={
            "id": seeded["admin"].id,
            "name": "Admin User",
            "email": "john@example.com",
            "department_id": seeded["department"].id,
            "scope_id": seeded["scope"].id,
        },
        headers=admin_headers,
    )
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"]


async def test_update_unknown_user_returns_404(client, admin_headers, seeded):
    response = await client.patch(
        "/api/v1/admin/users/",
        json={
            "id": 9999,
            "name": "Ghost User",
            "email": "ghost@example.com",
            "department_id": 1,
            "scope_id": 1,
        },
        headers=admin_headers,
    )
    assert response.status_code == 404


async def test_update_password_with_mismatched_confirmation_returns_422(
    client, admin_headers, seeded
):
    response = await client.patch(
        "/api/v1/admin/users/password",
        json={
            "id": seeded["regular"].id,
            "new_password": "NewPass@123",
            "confirm_password": "Different@123",
        },
        headers=admin_headers,
    )
    assert response.status_code == 422


async def test_update_password_succeeds_and_new_password_works(
    client, admin_headers, seeded
):
    response = await client.patch(
        "/api/v1/admin/users/password",
        json={
            "id": seeded["regular"].id,
            "new_password": "NewPass@123",
            "confirm_password": "NewPass@123",
        },
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text

    login = await client.post(
        "/api/v1/user/auth/login",
        json={"username": "regularuser", "password": "NewPass@123"},
    )
    assert login.status_code == 200, login.text

    old_login = await client.post(
        "/api/v1/user/auth/login",
        json={"username": "regularuser", "password": "User@12345"},
    )
    assert old_login.status_code == 401


async def test_delete_user(client, admin_headers, seeded):
    response = await client.delete(
        f"/api/v1/admin/users/{seeded['regular'].id}", headers=admin_headers
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"] == seeded["regular"].id

    missing = await client.get(
        f"/api/v1/admin/users/{seeded['regular'].id}", headers=admin_headers
    )
    assert missing.status_code == 404


async def test_delete_unknown_user_returns_404(client, admin_headers, seeded):
    response = await client.delete("/api/v1/admin/users/9999", headers=admin_headers)
    assert response.status_code == 404


async def test_delete_user_that_owns_a_dataset_is_rejected_cleanly(
    client, admin_headers, seeded, db_session
):
    """A referenced user must not produce an unhandled 500."""
    from models.reference import AiTrainingDatasets

    dataset = AiTrainingDatasets(
        data_source_type="news",
        source="src",
        source_url_or_path="https://example.com",
        title="Title",
        content="Content",
        doc_type="text file",
        user_id=seeded["regular"].id,
        scope_id=seeded["scope"].id,
        department_id=seeded["department"].id,
        department_ids=[seeded["department"].id],
        scope_ids=[seeded["scope"].id],
    )
    db_session.add(dataset)
    await db_session.commit()

    response = await client.delete(
        f"/api/v1/admin/users/{seeded['regular'].id}", headers=admin_headers
    )
    assert response.status_code == 400, response.text
    assert "dataset" in response.json()["detail"].lower()

    # the dataset must still exist
    still_there = await db_session.execute(
        select(AiTrainingDatasets).where(
            AiTrainingDatasets.id == dataset.id
        )
    )
    assert still_there.scalar_one() is not None
