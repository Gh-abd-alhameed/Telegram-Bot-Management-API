"""The lifetime of an API key.

An API key is created with an explicit expiry and stops working when that
moment is reached. The choice is made by the owner of the key (the end user
for their own keys, the administrator for a key created on behalf of a user),
so the rules live in one place that both panels share.

The database stores the result as a plain timestamp in ``api_keys.expires_at``:
``NULL`` means the key never expires.
"""

from datetime import datetime, timedelta, timezone

from core.enums import ApiKeyExpiry


# How long each choice keeps the key alive. ``None`` means "no limit".
API_KEY_EXPIRY_DAYS: dict[ApiKeyExpiry, int | None] = {
    ApiKeyExpiry.SEVEN_DAYS: 7,
    ApiKeyExpiry.ONE_MONTH: 30,
    ApiKeyExpiry.SIX_MONTHS: 182,
    ApiKeyExpiry.ONE_YEAR: 365,
    ApiKeyExpiry.UNLIMITED: None,
}


def _now(now: datetime | None = None) -> datetime:
    """Return an aware UTC timestamp."""
    if now is None:
        return datetime.now(timezone.utc)
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now


def resolve_expires_at(
    expiry: ApiKeyExpiry,
    now: datetime | None = None,
) -> datetime | None:
    """Translate an expiry choice into the moment the key stops working.

    ``None`` is returned for an unlimited key, which is stored as ``NULL``.
    """
    days = API_KEY_EXPIRY_DAYS[expiry]
    if days is None:
        return None
    return _now(now) + timedelta(days=days)


def is_key_expired(
    expires_at: datetime | None,
    now: datetime | None = None,
) -> bool:
    """Whether a key has reached the end of its lifetime.
    
    A key without an expiry never expires.
    """
    if expires_at is None:
        return False
    return expires_at <= _now(now)
