"""JWT authentication service.

The access token is a signed JWT with a real expiry: it carries ``iat`` and
``exp`` and the verification refuses a token that has passed that moment.

A refresh token is *not* a JWT. It is an opaque random value that is stored
as a SHA-256 digest in the ``sessions`` table, so a session can be rotated
and revoked. See ``services/session_service.py``.
"""

from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import uuid4

import jwt

from core.config import settings


def create_principal_token(
    *,
    principal_type: Literal["admin", "user"],
    principal_id: int,
    username: str,
) -> str:
    """Issue a token that identifies *which table* it belongs to.

    The admin and user tables use independent id sequences. Without the
    ``principal_type`` claim an admin token could be replayed against the
    user API whenever the numeric ids happen to match.
    """
    id_claim = "admin_id" if principal_type == "admin" else "user_id"
    return create_access_token(
        {
            "sub": username,
            "principal_type": principal_type,
            id_claim: str(principal_id),
        }
    )


def create_access_token(data: dict) -> str:
    """Issue a signed JWT access token using a secret key from environment and a fixed algorithm.

    Claims added automatically:
    - sub: the identifier of the principal
    - jti: unique token identifier
    - iat: the moment the token was issued
    - exp: the moment the token stops being valid

    The lifetime comes from ``settings.ACCESS_TOKEN_EXPIRE_DAYS``. A caller
    cannot extend it: an ``exp`` that is already in ``data`` is overwritten.
    """
    now = datetime.now(timezone.utc)
    to_encode = data.copy()
    to_encode.update(
        {
            "sub": str(data.get("sub", data.get("username", ""))),
            "jti": str(uuid4()),
            "iat": int(now.timestamp()),
            "exp": int(
                (
                    now + timedelta(days=settings.ACCESS_TOKEN_EXPIRE_DAYS)
                ).timestamp()
            ),
        }
    )
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def verify_access_token(token: str) -> dict:
    """Decode a JWT and verify its signature *and* its expiry.

    The algorithm is taken from the settings and never from the token
    header, so a token that asks for ``alg: none`` or for another algorithm
    is rejected. A token without ``exp`` is rejected as well: a token that
    never expires would outlive the session it belongs to.
    """
    payload = jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[settings.ALGORITHM],
        options={"require": ["exp", "iat", "sub"]},
    )
    return payload
