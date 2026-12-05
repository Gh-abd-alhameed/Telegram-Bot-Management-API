"""Refresh tokens and the sessions they belong to.

An access token is a stateless JWT: it cannot be withdrawn before it
expires. A session is the stateful half of the authentication. It holds the
digest of the refresh token, so the token can be rotated on every use and
revoked on logout.

The rules that both panels share live here:

* the refresh token is an opaque random value, never a JWT;
* only its SHA-256 digest is stored, so a leaked database row cannot be
  replayed as a token;
* every use rotates the token: the old one stops working immediately, so a
  stolen refresh token is usable at most once;
* a session belongs to exactly one principal, a dashboard account or an end
  user.
"""

import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from helper.utils import hash_token
from models.reference import Session


def generate_refresh_token() -> str:
    """Return a fresh opaque refresh token.

    The value is 256 bits of randomness from the operating system. It is
    handed to the client once and never stored: only its digest is.
    """
    return secrets.token_urlsafe(32)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def refresh_expiry(now: datetime | None = None) -> datetime:
    """The moment a session that is created now stops being refreshable."""
    return (now or _now()) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)


async def create_session(
    db: AsyncSession,
    *,
    principal_type: str,
    principal_id: int,
    now: datetime | None = None,
) -> tuple[str, Session]:
    """Open a session and return the raw refresh token with its row.

    The raw token is returned once, to the caller that hands it to the
    client. It is not recoverable afterwards.
    """
    raw_token = generate_refresh_token()
    session = Session(
        admin_id=principal_id if principal_type == "admin" else None,
        user_id=principal_id if principal_type == "user" else None,
        refresh_token_hash=hash_token(raw_token),
        expires_at=refresh_expiry(now),
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return raw_token, session


async def find_session(db: AsyncSession, raw_refresh_token: str) -> Session:
    """Return the session a refresh token belongs to.

    An unknown, revoked or expired token is refused with the same answer,
    so the caller cannot tell the three apart.
    """
    if not raw_refresh_token:
        raise _invalid_refresh_token()

    result = await db.execute(
        select(Session).where(
            Session.refresh_token_hash == hash_token(raw_refresh_token)
        )
    )
    session = result.unique().scalar_one_or_none()

    if session is None:
        raise _invalid_refresh_token()
    if session.revoked_at is not None:
        raise _invalid_refresh_token()
    if session.expires_at <= _now():
        raise _invalid_refresh_token()

    return session


async def rotate_session(
    db: AsyncSession,
    *,
    raw_refresh_token: str,
    principal_type: str,
    principal_id: int,
    username: str,
) -> tuple[str, str, Session]:
    """Exchange a refresh token for a new pair of tokens.

    The old token is revoked in the same transaction that creates the new
    one, so a refresh token can be used exactly once.
    """
    from services.auth_service import create_principal_token

    session = await find_session(db, raw_refresh_token)

    # The session must still belong to the principal that presents it.
    owner_id = session.admin_id if principal_type == "admin" else session.user_id
    if owner_id != principal_id:
        raise _invalid_refresh_token()

    new_raw_token = generate_refresh_token()
    session.refresh_token_hash = hash_token(new_raw_token)
    session.expires_at = refresh_expiry()
    session.revoked_at = None
    await db.commit()
    await db.refresh(session)

    access_token = create_principal_token(
        principal_type=principal_type,
        principal_id=principal_id,
        username=username,
    )
    return access_token, new_raw_token, session


async def revoke_session(db: AsyncSession, raw_refresh_token: str) -> bool:
    """Revoke the session a refresh token belongs to.

    Returns whether a session was revoked. An unknown token is not an
    error: the caller wanted it to stop working, and it does not.
    """
    if not raw_refresh_token:
        return False

    result = await db.execute(
        select(Session).where(
            Session.refresh_token_hash == hash_token(raw_refresh_token)
        )
    )
    session = result.unique().scalar_one_or_none()
    if session is None or session.revoked_at is not None:
        return False

    session.revoked_at = _now()
    await db.commit()
    return True


async def revoke_principal_sessions(
    db: AsyncSession,
    *,
    principal_type: str,
    principal_id: int,
) -> int:
    """Revoke every open session of one principal.

    The administrator uses it after a password reset: a leaked password
    must not leave a session behind that still works.
    """
    column = Session.admin_id if principal_type == "admin" else Session.user_id
    result = await db.execute(
        update(Session)
        .where(column == principal_id, Session.revoked_at.is_(None))
        .values(revoked_at=_now())
    )
    await db.commit()
    return result.rowcount or 0


def _invalid_refresh_token() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="The refresh token is not valid.",
        headers={"WWW-Authenticate": "Bearer"},
    )
