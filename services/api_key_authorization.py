"""API-key authentication and permission checks.

This module deliberately knows nothing about the ``users`` or ``admins``
tables: it validates the key itself, and the caller
(``services.unified_authorization``) validates the key's owner. That keeps
this module independent of either authentication surface.
"""

from fastapi import HTTPException, status
from fastapi.security import APIKeyHeader
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.reference import (
    ApiKey,
    Permission,
    api_key_role_permissions,
    api_key_roles_assoc,
)
from helper.utils import hash_api_key
from services.api_key_service import is_key_expired


api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
)


def api_key_unauthorized(
    message: str = "Invalid or missing API key.",
) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message,
        headers={"WWW-Authenticate": "ApiKey"},
    )


async def find_active_api_key(
    raw_api_key: str,
    db: AsyncSession,
) -> ApiKey:
    """Validate the supplied API key against the stored SHA-256 digest.

    The raw key is never stored: `api_keys.key_hash` holds its SHA-256
    digest. Because the digest is deterministic it can be looked up
    directly through the unique index on `key_hash`, so the verification
    costs a single indexed query instead of verifying every stored hash.

    The stored digest is a lookup value, never a credential: sending it
    back as the API key does not authenticate, because the digest of the
    digest does not match the stored one.

    A key that reached the end of its lifetime is refused, and so is a key
    that was deactivated by its owner or by an administrator.

    The owner's ``is_active`` state is checked by the caller, after this
    function returns, so this module does not depend on the user identity
    helpers.
    """

    if not raw_api_key:
        raise api_key_unauthorized()

    fingerprint = hash_api_key(raw_api_key)

    statement = select(ApiKey).where(
        ApiKey.key_hash == fingerprint,
        ApiKey.is_active.is_(True),
    )

    result = await db.execute(statement)
    api_key = result.unique().scalar_one_or_none()

    if api_key is None:
        raise api_key_unauthorized()

    if is_key_expired(api_key.expires_at):
        raise api_key_unauthorized("API key has expired.")

    return api_key


async def api_key_has_permission(
    db: AsyncSession,
    api_key: ApiKey,
    permission_code: str,
) -> bool:
    """Check permissions granted through the API key's roles."""

    permission_exists = exists().where(
        api_key_roles_assoc.c.api_key_id == api_key.id,
        api_key_role_permissions.c.api_key_role_id
        == api_key_roles_assoc.c.role_id,
        api_key_role_permissions.c.permission_id == Permission.id,
        Permission.backend_code == permission_code,
    )

    statement = select(permission_exists)

    return bool(await db.scalar(statement))
