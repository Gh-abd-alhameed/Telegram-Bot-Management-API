"""JWT authentication and database-backed permission dependencies for admins.

This module is the admin side of the split authentication model:

* ``services.authorization``          -> the ``admins`` table (dashboard).
* ``services.unified_authorization``  -> the ``users`` table + API keys.

A JWT carries ``principal_type``. An admin token (``principal_type="admin"``)
is rejected here if it was issued for a user, and vice versa, because the two
tables have independent id sequences and a numeric id alone is ambiguous.
"""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.postgres import get_db
from models.reference import Admin, Permission, admin_roles, role_permissions
from services.auth_service import verify_access_token
from sqlalchemy.orm import selectinload, joinedload

# JWT is required by default for routes using this module directly.
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/admin/auth/login",
)


def unauthorized(message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message,
        headers={"WWW-Authenticate": "Bearer"},
    )


def read_admin_id(token: str) -> int:
    """Validate the JWT and extract the admin ID.

    The ``principal_type`` claim is mandatory: it is what keeps an admin
    token from being replayed against the user API (and vice versa).
    """
    try:
        payload = verify_access_token(token)
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise unauthorized("Invalid authentication token.") from exc

    if payload.get("principal_type") != "admin":
        raise unauthorized("This token was not issued for the administration panel.")

    admin_id = payload.get("admin_id")

    if admin_id is None:
        raise unauthorized("Token is missing the admin identifier.")

    try:
        return int(admin_id)
    except (TypeError, ValueError) as exc:
        raise unauthorized("Token contains an invalid admin identifier.") from exc


async def find_active_admin(
    db: AsyncSession,
    admin_id: int,
) -> Admin:
    """Return the admin only if the account exists and is active."""
    statement = (
        select(Admin)
        .options(selectinload(Admin.roles), joinedload(Admin.scope))
        .where(
            Admin.id == admin_id,
            Admin.is_active.is_(True),
        )
    )

    result = await db.execute(statement)
    admin = result.unique().scalar_one_or_none()

    if admin is None:
        raise unauthorized("Admin does not exist or the account is inactive.")

    return admin


async def get_current_active_admin(
    token: Annotated[str, Depends(oauth2_scheme)],
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Admin:
    """Authenticate a JWT and return its active database admin."""
    admin_id = read_admin_id(token)
    admin = await find_active_admin(db, admin_id)
    # Identity for the rate-limit counters (core.rate_limit). Decorated
    # routes key their counters on this principal instead of the IP.
    request.state.principal_key = f"admin:{admin.id}"
    return admin


async def admin_has_permission(
    db: AsyncSession,
    current_admin: Admin,
    permission_code: str,
) -> bool:
    """Check whether any role assigned to the admin grants the permission."""
    permission_exists = exists().where(
        admin_roles.c.admin_id == current_admin.id,
        role_permissions.c.role_id == admin_roles.c.role_id,
        role_permissions.c.permission_id == Permission.id,
        Permission.backend_code == permission_code,
    )

    statement = select(permission_exists)

    return bool(await db.scalar(statement))


def require_permission(
    permission_code: str,
    allowed_layers: list[str] | None = None,
):
    """Create a dependency that checks the admin's permission.

    ``allowed_layers`` is accepted only for backwards compatibility with
    call sites written before the table split. The layer is now expressed by
    the table itself: this dependency can only ever return an ``Admin``.
    """

    if not permission_code or not permission_code.strip():
        raise ValueError("permission_code must be a non-empty string.")

    async def check_permission(
        current_admin: Annotated[
            Admin,
            Depends(get_current_active_admin),
        ],
        db: Annotated[AsyncSession, Depends(get_db)],
    ) -> Admin:
        allowed = await admin_has_permission(
            db=db,
            current_admin=current_admin,
            permission_code=permission_code,
        )

        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have the required permission.",
            )

        return current_admin

    return check_permission
