"""Authentication tests: login, /me, JWT handling and inactive accounts."""

import jwt
import pytest

from core.config import settings
from services.auth_service import create_access_token, verify_access_token

LOGIN_URL = "/api/v1/admin/auth/login"
ME_URL = "/api/v1/user/me/"


# ---------------------------------------------------------------- login ----
async def test_login_success_returns_token_and_user(client, seeded):
    response = await client.post(
        LOGIN_URL,
        json={"username": "adminuser", "password": "Admin@12345"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == 200
    assert body["message"] == "Login successful."
    data = body["data"]
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["user"]["username"] == "adminuser"
    # The dashboard account lives in `admins`; the layer is the table itself.
    assert "role_layer" not in data["user"]


async def test_login_never_returns_password_hash(client, seeded):
    response = await client.post(
        LOGIN_URL,
        json={"username": "adminuser", "password": "Admin@12345"},
    )
    assert response.status_code == 200
    assert "password" not in response.text.lower()
    assert "$2b$" not in response.text


async def test_login_with_wrong_password_returns_401(client, seeded):
    response = await client.post(
        LOGIN_URL,
        json={"username": "adminuser", "password": "Wrong@12345"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid login credentials."


async def test_login_with_unknown_username_returns_401(client, seeded):
    response = await client.post(
        LOGIN_URL,
        json={"username": "nosuchuser", "password": "Admin@12345"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid login credentials."


async def test_login_rejects_weak_password_format(client, seeded):
    response = await client.post(
        LOGIN_URL,
        json={"username": "adminuser", "password": "weak"},
    )
    assert response.status_code == 422


async def test_admin_login_rejects_an_end_user_account(client, seeded):
    """The dashboard login only accepts rows from the `admins` table."""
    response = await client.post(
        LOGIN_URL,
        json={"username": "regularuser", "password": "User@12345"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid login credentials."


async def test_user_login_accepts_an_end_user_account(client, seeded):
    """The user panel login accepts rows from the `users` table."""
    response = await client.post(
        "/api/v1/user/auth/login",
        json={"username": "regularuser", "password": "User@12345"},
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["user"]["username"] == "regularuser"


async def test_user_login_rejects_an_admin_account(client, seeded):
    """A dashboard account cannot sign in to the end-user panel."""
    response = await client.post(
        "/api/v1/user/auth/login",
        json={"username": "adminuser", "password": "Admin@12345"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid login credentials."


# ------------------------------------------------------------------ /me ----
async def test_me_returns_current_user(client, user_headers):
    response = await client.get(ME_URL, headers=user_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == 200
    assert body["data"]["user"]["username"] == "regularuser"
    assert body["data"]["user"]["email"] == "user@example.com"


async def test_me_without_token_returns_401(client, seeded):
    response = await client.get(ME_URL)
    assert response.status_code == 401


async def test_me_with_malformed_token_returns_401(client, seeded):
    response = await client.get(ME_URL, headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401


# Wrong secrets are intentionally long: PyJWT warns about HMAC keys below
# 32 bytes (RFC 7518 §3.2), and the tests only need the signature to mismatch.
_LONG_WRONG_SECRET = "wrong-secret-long-enough-to-satisfy-rfc7518-hmac-sha256"


async def test_me_with_token_signed_by_wrong_secret_returns_401(client, seeded):
    forged = jwt.encode(
        {"sub": "regularuser", "user_id": str(seeded["regular"].id)},
        _LONG_WRONG_SECRET,
        algorithm="HS256",
    )
    response = await client.get(ME_URL, headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401


async def test_me_rejects_unsigned_alg_none_token(client, seeded):
    """`alg: none` must never be accepted."""
    forged = jwt.encode(
        {"sub": "regularuser", "user_id": str(seeded["regular"].id)},
        key="",
        algorithm="none",
    )
    response = await client.get(ME_URL, headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401


async def test_me_rejects_an_admin_token(client, admin_headers):
    """The two panels never share a token."""
    response = await client.get(ME_URL, headers=admin_headers)
    assert response.status_code == 401


async def test_me_with_inactive_user_token_returns_401(client, db_session, seeded):
    """An account that was deactivated must not be able to use an old token."""
    from helper.utils import get_password_hash
    from models.reference import User
    from services.auth_service import create_principal_token

    inactive = User(
        name="Inactive User",
        username="inactiveuser",
        email="inactiveuser@example.com",
        password=get_password_hash("User@12345"),
        department_id=seeded["department"].id,
        scope_id=seeded["scope"].id,
        is_active=False,
    )
    db_session.add(inactive)
    await db_session.commit()

    token = create_principal_token(
        principal_type="user",
        principal_id=inactive.id,
        username=inactive.username,
    )
    response = await client.get(
        ME_URL, headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 401


async def test_admin_endpoint_with_inactive_admin_token_returns_401(
    client, inactive_headers
):
    response = await client.get("/api/v1/admin/users/", headers=inactive_headers)
    assert response.status_code == 401


async def test_admin_endpoint_with_a_user_token_returns_401(client, user_headers):
    """An end-user token must never reach the dashboard."""
    response = await client.get("/api/v1/admin/users/", headers=user_headers)
    assert response.status_code == 401


# ------------------------------------------------------- token service -----
def test_create_access_token_contains_expected_claims(seeded):
    token = create_access_token({"sub": "adminuser", "user_id": "7"})
    payload = verify_access_token(token)
    assert payload["sub"] == "adminuser"
    assert payload["user_id"] == "7"
    assert payload["jti"]
    assert payload["exp"]
    assert payload["iat"]


def test_verify_access_token_rejects_wrong_signature():
    token = jwt.encode({"sub": "x"}, _LONG_WRONG_SECRET, algorithm="HS256")
    with pytest.raises(jwt.PyJWTError):
        verify_access_token(token)


def test_verify_access_token_rejects_malformed_token():
    with pytest.raises(jwt.PyJWTError):
        verify_access_token("clearly-not-a-jwt")


def test_settings_secret_is_not_the_default_production_value():
    """The signing secret must come from the environment, not a hardcoded default."""
    assert settings.SECRET_KEY != "change-me-in-production"
    assert settings.ALGORITHM == "HS256"
