"""Rate-limit tests for the slowapi integration.

The suite's conftest starts the integration disabled
(``RATE_LIMIT_ENABLED=false``), so these tests enable the limiter on the
imported singleton, drive the real in-memory storage, and restore the
state afterwards. The test database remains ``ai_training_test``.

The tests do not assume a particular limiter strategy: they only assert
that a client over its limit receives 429 with the project contract
``{status, message, data}`` and that a different principal keeps its own
counter.
"""

import pytest

from core.config import settings
from core.rate_limit import limiter


@pytest.fixture()
def enabled_limiter():
    """Enable rate limiting for one test and restore the state afterwards."""
    previous_enabled = limiter.enabled
    limiter.enabled = True
    try:
        yield limiter
    finally:
        limiter.enabled = previous_enabled
        limiter.reset()


async def _login(client, ip: str | None = None):
    """POST the admin login route with credentials that are well-formed but
    do not match any account (the schema validates the password format, so a
    deliberately weak password would fail with 422 before reaching the
    rate-limit counter or the authentication check)."""
    headers = {"X-Forwarded-For": ip} if ip else None
    return await client.post(
        "/api/v1/admin/auth/login",
        json={"username": "nobody", "password": "Wrong@12345"},
        headers=headers,
    )


class TestLoginLimit:
    """POST /api/v1/admin/auth/login is limited to LIMIT_AUTH_LOGIN (5/min)."""

    @pytest.mark.asyncio
    async def test_over_limit_returns_429_contract(self, client, enabled_limiter):
        statuses = [(await _login(client)).status_code for _ in range(6)]
        assert statuses[:5] == [401, 401, 401, 401, 401]
        assert statuses[5] == 429

        response = await _login(client)
        assert response.status_code == 429
        assert response.headers.get("Retry-After") is not None
        payload = response.json()
        assert payload["status"] == 429
        assert isinstance(payload["message"], str) and payload["message"]
        assert payload["data"] is None

    @pytest.mark.asyncio
    async def test_limit_is_per_client_ip(self, client, enabled_limiter):
        """A second caller (different IP) keeps its own counter."""
        for _ in range(5):
            await _login(client, ip="10.0.0.1")
        response = await _login(client, ip="10.0.0.2")
        assert response.status_code == 401


class TestDisabled:
    """With RATE_LIMIT_ENABLED=false (the suite default) nothing is limited."""

    @pytest.mark.asyncio
    async def test_no_limit_when_disabled(self, client):
        assert limiter.enabled == settings.RATE_LIMIT_ENABLED
        for _ in range(10):
            response = await _login(client)
            assert response.status_code == 401
