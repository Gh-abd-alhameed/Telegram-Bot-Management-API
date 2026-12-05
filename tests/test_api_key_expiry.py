"""An API key stops working when it reaches the end of its lifetime.

The owner chooses one of five options when the key is created: 7 days,
1 month, 6 months, 1 year or no limit at all. The choice is stored as a plain
timestamp, so the database keeps the answer even when the code changes.
"""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from core.enums import ApiKeyExpiry
from models.reference import ApiKey
from services.api_key_authorization import find_active_api_key
from services.api_key_service import (
    API_KEY_EXPIRY_DAYS,
    is_key_expired,
    resolve_expires_at,
)


async def _create_key(client, admin_headers, seeded, expiry="1m", name="Key"):
    response = await client.post(
        "/api/v1/admin/api-keys/",
        json={
            "user_id": seeded["regular"].id,
            "name": name,
            "expiry": expiry,
        },
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


# ------------------------------------------------------------ the choices --
def test_the_five_choices_are_available():
    assert {choice.value for choice in ApiKeyExpiry} == {
        "7d",
        "1m",
        "6m",
        "1y",
        "never",
    }


def test_each_choice_maps_to_its_lifetime():
    assert API_KEY_EXPIRY_DAYS[ApiKeyExpiry.SEVEN_DAYS] == 7
    assert API_KEY_EXPIRY_DAYS[ApiKeyExpiry.ONE_MONTH] == 30
    assert API_KEY_EXPIRY_DAYS[ApiKeyExpiry.SIX_MONTHS] == 182
    assert API_KEY_EXPIRY_DAYS[ApiKeyExpiry.ONE_YEAR] == 365
    assert API_KEY_EXPIRY_DAYS[ApiKeyExpiry.UNLIMITED] is None


def test_an_unlimited_key_has_no_expiry():
    assert resolve_expires_at(ApiKeyExpiry.UNLIMITED) is None


def test_the_expiry_is_measured_from_now():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert resolve_expires_at(ApiKeyExpiry.SEVEN_DAYS, now) == (
        now + timedelta(days=7)
    )


def test_a_key_without_an_expiry_never_expires():
    assert is_key_expired(None) is False


def test_a_key_past_its_expiry_is_expired():
    now = datetime.now(timezone.utc)
    assert is_key_expired(now - timedelta(seconds=1), now) is True
    assert is_key_expired(now + timedelta(seconds=1), now) is False


# --------------------------------------------------------------- the API ---
async def test_the_creation_stores_the_chosen_expiry(
    client, admin_headers, seeded, db_session
):
    created = await _create_key(client, admin_headers, seeded, expiry="7d")

    stored = (
        await db_session.execute(
            select(ApiKey).where(ApiKey.id == created["id"])
        )
    ).scalar_one()
    assert stored.expires_at is not None
    assert stored.expires_at > datetime.now(timezone.utc)
    assert stored.expires_at <= datetime.now(timezone.utc) + timedelta(days=7)


async def test_an_unlimited_key_is_stored_without_an_expiry(
    client, admin_headers, seeded, db_session
):
    created = await _create_key(client, admin_headers, seeded, expiry="never")

    stored = (
        await db_session.execute(
            select(ApiKey).where(ApiKey.id == created["id"])
        )
    ).scalar_one()
    assert stored.expires_at is None


async def test_the_response_reports_the_expiry(
    client, admin_headers, seeded
):
    created = await _create_key(client, admin_headers, seeded, expiry="1m")
    assert created["expires_at"] is not None

    listing = await client.get("/api/v1/admin/api-keys/", headers=admin_headers)
    assert listing.status_code == 200
    assert listing.json()["data"]["items"][0]["expires_at"] is not None


async def test_an_unknown_expiry_is_rejected(client, admin_headers, seeded):
    response = await client.post(
        "/api/v1/admin/api-keys/",
        json={
            "user_id": seeded["regular"].id,
            "name": "Bad Expiry",
            "expiry": "10 years",
        },
        headers=admin_headers,
    )
    assert response.status_code == 422, response.text


async def test_the_expiry_is_required(client, admin_headers, seeded):
    response = await client.post(
        "/api/v1/admin/api-keys/",
        json={"user_id": seeded["regular"].id, "name": "No Expiry"},
        headers=admin_headers,
    )
    assert response.status_code == 422, response.text


async def test_an_expired_key_is_refused(client, admin_headers, seeded, db_session):
    """The key stops working the moment its lifetime is over."""
    created = await _create_key(client, admin_headers, seeded, expiry="1m")

    key = (
        await db_session.execute(
            select(ApiKey).where(ApiKey.id == created["id"])
        )
    ).scalar_one()
    key.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    await db_session.commit()

    with pytest.raises(Exception) as exc_info:
        await find_active_api_key(raw_api_key=created["key"], db=db_session)
    assert getattr(exc_info.value, "status_code", None) == 401
    assert "expired" in str(exc_info.value.detail).lower()


async def test_a_valid_key_is_still_accepted(
    client, admin_headers, seeded, db_session
):
    created = await _create_key(client, admin_headers, seeded, expiry="1m")

    found = await find_active_api_key(raw_api_key=created["key"], db=db_session)
    assert found.id == created["id"]
