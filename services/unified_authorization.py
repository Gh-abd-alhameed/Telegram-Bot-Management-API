"""JWT/API-key authentication for the end-user API.

This module is the user side of the split authentication model:

* ``services.authorization``          -> the ``admins`` table (dashboard).
* ``services.unified_authorization``  -> the ``users`` table + API keys.

The JWT must carry ``principal_type="user"``. An admin token is rejected here
even when the numeric id exists in ``users`` as well.
"""

from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, Security, status
from fastapi.security import APIKeyHeader, OAuth2PasswordBearer
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.postgres import get_db
from models.reference import (
    ApiKey,
    Permission,
    User,
    role_permissions,
    user_roles,
)
from services.api_key_authorization import (
    api_key_has_permission,
    find_active_api_key,
)
from services.auth_service import verify_access_token


# Optional here so a missing JWT does not stop API-key authentication.
optional_oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/user/auth/login",
    auto_error=False,
)

optional_api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
)


@dataclass(frozen=True)
class AuthPrincipal:
    """The authenticated user and the method used for authentication."""

    user: User
    auth_type: str  # "jwt" | "api_key"
    api_key: ApiKey | None = None


def authentication_error(message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def find_active_user(
    db: AsyncSession,
    user_id: int,
) -> User:
    """Return the user only if the account exists and is active."""
    statement = select(User).where(
        User.id == user_id,
        User.is_active.is_(True),
    )

    result = await db.execute(statement)
    user = result.unique().scalar_one_or_none()

    if user is None:
        raise authentication_error("User does not exist or the account is inactive.")

    return user


def read_user_id(token: str) -> int:
    """Validate the JWT and extract the user ID.

    The ``principal_type`` claim is mandatory: an admin token must never be
    accepted by the user API, because the two tables have independent ids.
    """
    try:
        payload = verify_access_token(token)
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise authentication_error("Invalid authentication token.") from exc

    if payload.get("principal_type") != "user":
        raise authentication_error("This token was not issued for the user panel.")

    user_id = payload.get("user_id")

    if user_id is None:
        raise authentication_error("Token is missing the user identifier.")

    try:
        return int(user_id)
    except (TypeError, ValueError) as exc:
        raise authentication_error(
            "Token contains an invalid user identifier."
        ) from exc


async def user_has_permission(
    db: AsyncSession,
    current_user: User,
    permission_code: str,
) -> bool:
    """Check whether any role assigned to the user grants the permission."""
    permission_exists = exists().where(
        user_roles.c.user_id == current_user.id,
        role_permissions.c.role_id == user_roles.c.role_id,
        role_permissions.c.permission_id == Permission.id,
        Permission.backend_code == permission_code,
    )

    statement = select(permission_exists)

    return bool(await db.scalar(statement))


async def get_current_principal(
    token: Annotated[
        str | None,
        Depends(optional_oauth2_scheme),
    ],
    raw_api_key: Annotated[
        str | None,
        Security(optional_api_key_header),
    ],
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AuthPrincipal:
    """Use JWT first; use API key only when JWT is absent."""

    # Priority 1: If a Bearer token exists, it must validate.
    # An invalid JWT must never fall back to the API key.
    if token:
        user_id = read_user_id(token)

        user = await find_active_user(
            db=db,
            user_id=user_id,
        )

        # Identity for the rate-limit counters (core.rate_limit).
        request.state.principal_key = f"user:{user.id}"

        return AuthPrincipal(
            user=user,
            auth_type="jwt",
        )

    # Priority 2: API key is considered only if JWT is absent.
    if raw_api_key:
        api_key = await find_active_api_key(
            raw_api_key=raw_api_key,
            db=db,
        )

        # The key only identifies its owner. The owner must still be active
        # on every request; this check lives here so that
        # ``api_key_authorization`` stays independent of the user table.
        user = await find_active_user(
            db=db,
            user_id=int(api_key.user_id),
        )

        # Identity for the rate-limit counters (core.rate_limit). An API key
        # resolves to its owner, so the key and the owner's JWT share one
        # counter set under the same principal.
        request.state.principal_key = f"user:{user.id}"

        return AuthPrincipal(
            user=user,
            auth_type="api_key",
            api_key=api_key,
        )

    raise authentication_error("Provide a Bearer token or an X-API-Key header.")


def require_unified_permission(
    permission_code: str,
    allowed_layers: list[str] | None = None,
):
    """Check the permission for a JWT-authenticated user or an API key.

    ``allowed_layers`` is accepted only for backwards compatibility. The
    user table is the layer: an admin token is rejected by
    ``read_user_id`` before the permission is ever checked.
    """

    if not permission_code or not permission_code.strip():
        raise ValueError("permission_code must be a non-empty string.")

    async def check_permission(
        principal: Annotated[
            AuthPrincipal,
            Depends(get_current_principal),
        ],
        db: Annotated[AsyncSession, Depends(get_db)],
    ) -> User:
        user = principal.user

        # The user must currently have the permission.
        user_allowed = await user_has_permission(
            db=db,
            current_user=user,
            permission_code=permission_code,
        )

        if not user_allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The user does not have the required permission.",
            )

        # API-key authentication additionally requires the key's permission.
        if principal.auth_type == "api_key":
            api_key = principal.api_key
            if api_key is None:
                raise authentication_error("API key authentication state is invalid.")
            key_allowed = await api_key_has_permission(
                db=db,
                api_key=api_key,
                permission_code=permission_code,
            )
            if not key_allowed:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=("This API key does not have the required permission."),
                )
        return user

    return check_permission
