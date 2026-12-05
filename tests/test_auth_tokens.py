"""The lifetime of the tokens: expiry, refresh and logout.

The access token is a signed JWT with a real expiry. The refresh token is
an opaque value that is stored as a digest, is rotated on every use and can
be revoked on logout. Both panels behave the same way, but a token of one
panel never works on the other.
"""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select

from core.config import settings
from models.reference import Session
from services.auth_service import create_access_token, verify_access_token


ADMIN_LOGIN = "/api/v1/admin/auth/login"
USER_LOGIN = "/api/v1/user/auth/login"
ADMIN_REFRESH = "/api/v1/admin/auth/refresh"
USER_REFRESH = "/api/v1/user/auth/refresh"
ADMIN_LOGOUT = "/api/v1/admin/auth/logout"
USER_LOGOUT = "/api/v1/user/auth/logout"
ME_URL = "/api/v1/user/me/"


# ------------------------------------------------------------ access token --
def test_the_access_token_carries_an_expiry():
    token = create_access_token({"sub": "someone", "user_id": "7"})
    payload = verify_access_token(token)

    assert payload["iat"]
    assert payload["exp"]
    assert payload["exp"] > payload["iat"]


def test_the_access_token_lives_for_one_month():
    token = create_access_token({"sub": "someone"})
    payload = verify_access_token(token)

    lifetime = datetime.fromtimestamp(
        payload["exp"], tz=timezone.utc
    ) - datetime.fromtimestamp(payload["iat"], tz=timezone.utc)
    assert lifetime == timedelta(days=30)


def test_the_caller_cannot_extend_the_lifetime():
    """An ``exp`` that is already in the body is overwritten."""
    far_future = int(
        (datetime.now(timezone.utc) + timedelta(days=3650)).timestamp()
    )
    token = create_access_token({"sub": "someone", "exp": far_future})
    payload = verify_access_token(token)

    assert payload["exp"] < far_future


def test_a_token_without_an_expiry_is_refused():
    """A token that never expires would outlive its session."""
    forged = jwt.encode(
        {"sub": "regularuser", "user_id": "1", "iat": 1},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    with pytest.raises(jwt.MissingRequiredClaimError):
        verify_access_token(forged)


def test_an_expired_token_is_refused():
    past = int((datetime.now(timezone.utc) - timedelta(days=1)).timestamp())
    forged = jwt.encode(
        {
            "sub": "regularuser",
            "user_id": "1",
            "principal_type": "user",
            "iat": past - 10,
            "exp": past,
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    with pytest.raises(jwt.ExpiredSignatureError):
        verify_access_token(forged)


async def test_an_expired_token_is_refused_by_the_api(client, seeded):
    past = int((datetime.now(timezone.utc) - timedelta(days=1)).timestamp())
    forged = jwt.encode(
        {
            "sub": "regularuser",
            "user_id": str(seeded["regular"].id),
            "principal_type": "user",
            "iat": past - 10,
            "exp": past,
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    response = await client.get(
        ME_URL, headers={"Authorization": f"Bearer {forged}"}
    )
    assert response.status_code == 401


# ------------------------------------------------------------ refresh token --
async def _login(client, url, username, password):
    response = await client.post(
        url, json={"username": username, "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_the_login_hands_out_a_refresh_token(client, seeded):
    data = await _login(client, USER_LOGIN, "regularuser", "User@12345")

    assert data["access_token"]
    assert data["refresh_token"]
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 30 * 24 * 60 * 60


async def test_the_refresh_token_is_stored_as_a_digest(
    client, seeded, db_session
):
    data = await _login(client, USER_LOGIN, "regularuser", "User@12345")

    stored = (
        await db_session.execute(select(Session))
    ).scalars().all()
    assert len(stored) == 1
    assert stored[0].user_id == seeded["regular"].id
    assert stored[0].admin_id is None
    assert stored[0].refresh_token_hash != data["refresh_token"]
    assert len(stored[0].refresh_token_hash) == 64  # a sha-256 digest


async def test_the_refresh_returns_a_new_pair_of_tokens(client, seeded):
    data = await _login(client, USER_LOGIN, "regularuser", "User@12345")

    response = await client.post(
        USER_REFRESH, json={"refresh_token": data["refresh_token"]}
    )
    assert response.status_code == 200, response.text
    body = response.json()["data"]

    assert body["access_token"]
    assert body["refresh_token"]
    assert body["refresh_token"] != data["refresh_token"]
    assert body["expires_in"] == 30 * 24 * 60 * 60


async def test_a_refresh_token_can_be_used_only_once(client, seeded):
    """Rotating the token means a captured one is useless right away."""
    data = await _login(client, USER_LOGIN, "regularuser", "User@12345")

    first = await client.post(
        USER_REFRESH, json={"refresh_token": data["refresh_token"]}
    )
    assert first.status_code == 200

    second = await client.post(
        USER_REFRESH, json={"refresh_token": data["refresh_token"]}
    )
    assert second.status_code == 401


async def test_an_unknown_refresh_token_is_refused(client, seeded):
    response = await client.post(
        USER_REFRESH, json={"refresh_token": "a-token-that-never-existed"}
    )
    assert response.status_code == 401


async def test_the_new_access_token_works(client, seeded):
    data = await _login(client, USER_LOGIN, "regularuser", "User@12345")

    refreshed = await client.post(
        USER_REFRESH, json={"refresh_token": data["refresh_token"]}
    )
    token = refreshed.json()["data"]["access_token"]

    response = await client.get(
        ME_URL, headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"]["user"]["username"] == "regularuser"


async def test_the_admin_panel_refreshes_the_same_way(client, seeded):
    data = await _login(client, ADMIN_LOGIN, "adminuser", "Admin@12345")

    response = await client.post(
        ADMIN_REFRESH, json={"refresh_token": data["refresh_token"]}
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"]["access_token"]


async def test_a_user_refresh_token_does_not_work_on_the_admin_panel(
    client, seeded
):
    """The two panels never share a session."""
    data = await _login(client, USER_LOGIN, "regularuser", "User@12345")

    response = await client.post(
        ADMIN_REFRESH, json={"refresh_token": data["refresh_token"]}
    )
    assert response.status_code == 401


async def test_an_admin_refresh_token_does_not_work_on_the_user_panel(
    client, seeded
):
    data = await _login(client, ADMIN_LOGIN, "adminuser", "Admin@12345")

    response = await client.post(
        USER_REFRESH, json={"refresh_token": data["refresh_token"]}
    )
    assert response.status_code == 401


# ------------------------------------------------------------------ logout --
async def test_the_logout_revokes_the_session(client, seeded, db_session):
    data = await _login(client, USER_LOGIN, "regularuser", "User@12345")

    response = await client.post(
        USER_LOGOUT, json={"refresh_token": data["refresh_token"]}
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"] is True

    stored = (
        await db_session.execute(select(Session))
    ).scalars().all()
    assert stored[0].revoked_at is not None


async def test_a_revoked_refresh_token_no_longer_works(client, seeded):
    data = await _login(client, USER_LOGIN, "regularuser", "User@12345")

    await client.post(
        USER_LOGOUT, json={"refresh_token": data["refresh_token"]}
    )

    response = await client.post(
        USER_REFRESH, json={"refresh_token": data["refresh_token"]}
    )
    assert response.status_code == 401


async def test_the_logout_of_an_unknown_token_is_harmless(client, seeded):
    response = await client.post(
        USER_LOGOUT, json={"refresh_token": "a-token-that-never-existed"}
    )
    assert response.status_code == 200
    assert response.json()["data"] is False


async def test_the_access_token_survives_the_logout(client, seeded):
    """A stateless token stays valid until it expires. That is the rule."""
    data = await _login(client, USER_LOGIN, "regularuser", "User@12345")

    await client.post(
        USER_LOGOUT, json={"refresh_token": data["refresh_token"]}
    )

    response = await client.get(
        ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"}
    )
    assert response.status_code == 200, response.text


# -------------------------------------------------- a password reset closes --
async def test_a_password_reset_closes_the_open_sessions(
    client, admin_headers, seeded, db_session
):
    """A token that was captured with the old password stops working."""
    data = await _login(client, USER_LOGIN, "regularuser", "User@12345")

    reset = await client.patch(
        "/api/v1/admin/users/password",
        json={
            "id": seeded["regular"].id,
            "new_password": "Reset@12345",
            "confirm_password": "Reset@12345",
        },
        headers=admin_headers,
    )
    assert reset.status_code == 200, reset.text

    stored = (
        await db_session.execute(select(Session))
    ).scalars().all()
    assert stored[0].revoked_at is not None

    response = await client.post(
        USER_REFRESH, json={"refresh_token": data["refresh_token"]}
    )
    assert response.status_code == 401
