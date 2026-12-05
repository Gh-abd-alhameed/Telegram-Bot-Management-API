"""Tests for the user-specific dashboard summary endpoint."""

import pytest
from datetime import datetime, timedelta, timezone

SUMMARY_URL = "/api/v1/user/dashboard/summary"

ALERT_CODES = [
    "inactive_telegram_bots",
    "telegram_bots_without_webhook",
    "inactive_api_keys",
    "datasets_not_verified",
    "datasets_failed_processing",
    "users_without_roles",
    "inactive_users",
]


async def test_user_dashboard_requires_auth(client):
    response = await client.get(SUMMARY_URL)
    assert response.status_code == 401


async def test_user_dashboard_rejects_admin_jwt(client, admin_headers):
    """Admin token must be rejected with 401 on user surface."""
    response = await client.get(SUMMARY_URL, headers=admin_headers)
    assert response.status_code == 401


async def test_user_dashboard_requires_permission(client, no_perm_headers):
    """Admin token with no permission must be rejected with 401 (wrong principal_type)."""
    # Note: no_perm_headers uses admin token -> 401, not 403.
    # A true 403 requires a valid user token without dashboard_view permission.
    response = await client.get(SUMMARY_URL, headers=no_perm_headers)
    assert response.status_code == 401


async def test_user_dashboard_returns_own_data_only(client, user_headers, seeded):
    data = (await client.get(SUMMARY_URL, headers=user_headers)).json()["data"]
    assert data["kpis"]["users"]["total"] == 1
    assert data["scope"] == "user"
    assert set(data["kpis"]) == {
        "users",
        "telegram_bots",
        "telegram_chats",
        "api_keys",
        "datasets",
    }
    assert set(data["breakdowns"]) == {
        "bots_by_department",
        "datasets_by_source_type",
        "datasets_by_status",
    }
    assert set(data["trends"]) == {"telegram_bots", "api_keys"}
    assert [alert["code"] for alert in data["alerts"]] == ALERT_CODES


async def test_user_dashboard_schema_version_and_headers(client, user_headers):
    response = await client.get(SUMMARY_URL, headers=user_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == 200
    assert body["message"] == "success"
    data = body["data"]
    assert data["schema_version"] == 1
    assert "generated_at" in data
    assert data["scope"] == "user"
    assert "Cache-Control" in response.headers
    assert "Server-Timing" in response.headers
