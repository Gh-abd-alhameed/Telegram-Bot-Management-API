"""The administrator resets the password of an account.

The administrator does not know the old password, so the reset does not ask
for it. Every credential that was issued together with the old password must
stop working at the same moment: the API keys of the account are deactivated
in the same transaction.
"""

from sqlalchemy import select

from helper.utils import verify_password
from models.reference import ApiKey, User


async def _reset(client, admin_headers, user_id, **overrides):
    payload = {
        "id": user_id,
        "new_password": "Reset@12345",
        "confirm_password": "Reset@12345",
    }
    payload.update(overrides)
    return await client.patch(
        "/api/v1/admin/users/password", json=payload, headers=admin_headers
    )


async def _create_key(client, admin_headers, user_id, name="Key"):
    response = await client.post(
        "/api/v1/admin/api-keys/",
        json={"user_id": user_id, "name": name, "expiry": "1m"},
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_the_reset_does_not_ask_for_the_old_password(
    client, admin_headers, seeded
):
    """The body carries no old password at all."""
    response = await _reset(client, admin_headers, seeded["regular"].id)
    assert response.status_code == 200, response.text


async def test_the_reset_stores_the_new_password(
    client, admin_headers, seeded, db_session
):
    user_id = seeded["regular"].id
    await _reset(client, admin_headers, user_id)

    # The route used its own session. Selecting the column instead of the
    # entity reads the row straight from the database and is not served from
    # the identity map of this session.
    stored_hash = (
        await db_session.execute(
            select(User.password).where(User.id == user_id)
        )
    ).scalar_one()
    assert stored_hash != "Reset@12345"
    assert verify_password("Reset@12345", stored_hash)
    assert not verify_password("User@12345", stored_hash)


async def test_the_old_password_stops_working(
    client, admin_headers, seeded
):
    await _reset(client, admin_headers, seeded["regular"].id)

    login = await client.post(
        "/api/v1/user/auth/login",
        json={"username": "regularuser", "password": "User@12345"},
    )
    assert login.status_code == 401

    new_login = await client.post(
        "/api/v1/user/auth/login",
        json={"username": "regularuser", "password": "Reset@12345"},
    )
    assert new_login.status_code == 200, new_login.text


async def test_the_reset_invalidates_the_api_keys_of_the_account(
    client, admin_headers, seeded, db_session
):
    """A key that was created with the leaked password must not survive."""
    created = await _create_key(
        client, admin_headers, seeded["regular"].id, name="Leaked Key"
    )

    response = await _reset(client, admin_headers, seeded["regular"].id)
    assert response.status_code == 200, response.text

    stored = (
        await db_session.execute(
            select(ApiKey).where(ApiKey.id == created["id"])
        )
    ).scalar_one()
    assert stored.is_active is False

    # The key no longer authenticates.
    from services.api_key_authorization import find_active_api_key

    import pytest

    with pytest.raises(Exception) as exc_info:
        await find_active_api_key(raw_api_key=created["key"], db=db_session)
    assert getattr(exc_info.value, "status_code", None) == 401


async def test_the_reset_leaves_the_keys_of_other_accounts_alone(
    client, admin_headers, seeded, db_session
):
    from helper.utils import get_password_hash

    other = User(
        name="Other User",
        username="otheruser",
        email="otheruser@example.com",
        password=get_password_hash("User@12345"),
        department_id=seeded["department"].id,
        scope_id=seeded["scope"].id,
        is_active=True,
    )
    db_session.add(other)
    await db_session.commit()

    other_key = await _create_key(
        client, admin_headers, other.id, name="Other Key"
    )

    await _reset(client, admin_headers, seeded["regular"].id)

    stored = (
        await db_session.execute(
            select(ApiKey).where(ApiKey.id == other_key["id"])
        )
    ).scalar_one()
    assert stored.is_active is True


async def test_the_reset_of_an_unknown_account_returns_404(
    client, admin_headers, seeded
):
    response = await _reset(client, admin_headers, 9999)
    assert response.status_code == 404


async def test_the_reset_requires_a_matching_confirmation(
    client, admin_headers, seeded
):
    response = await _reset(
        client,
        admin_headers,
        seeded["regular"].id,
        confirm_password="Different@123",
    )
    assert response.status_code == 422


async def test_the_reset_requires_the_permission(
    client, no_perm_headers, seeded
):
    response = await _reset(client, no_perm_headers, seeded["regular"].id)
    assert response.status_code == 403
