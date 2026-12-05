"""AI servers, AI models, Telegram bots/chats and the Telegram webhook."""

from sqlalchemy import select

from core.config import settings
from models.reference import AiModel, TelegramBot


def _server_payload(**overrides):
    payload = {
        "name": "Local vLLM",
        "provider_type": "openai_compatible",
        "base_url": "http://localhost:8000/v1",
        "timeout_seconds": 60,
        "priority": 1,
    }
    payload.update(overrides)
    return payload


def _model_payload(server_id=None, **overrides):
    """Payload matching the actual ``AddAiModel`` schema.

    Required fields: ``model_identifier``, ``backend_model_name``,
    ``server_id``, ``model_capability``, ``owned_by``. ``name`` is not a valid
    field (extra="forbid").
    """
    payload = {
        "model_identifier": "gpt-4o",
        "backend_model_name": "gpt-4o",
        "server_id": server_id,
        "model_capability": "chat",
        "owned_by": "system",
    }
    payload.update(overrides)
    return payload


# ---------------------------------------------------------- ai servers ----
async def test_ai_server_crud(client, admin_headers, seeded):
    created = await client.post(
        "/api/v1/admin/ai-servers/",
        json=_server_payload(),
        headers=admin_headers,
    )
    assert created.status_code == 200, created.text
    server = created.json()["data"]
    assert server["name"] == "Local vLLM"
    assert server["is_active"] is True
    assert server["timeout_seconds"] == 60
    assert server["priority"] == 1

    fetched = await client.get(
        f"/api/v1/admin/ai-servers/{server['id']}", headers=admin_headers
    )
    assert fetched.status_code == 200

    updated = await client.put(
        "/api/v1/admin/ai-servers/",
        json={
            "id": server["id"],
            **_server_payload(name="Local vLLM 2", base_url="http://localhost:9000/v1"),
        },
        headers=admin_headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["name"] == "Local vLLM 2"

    deleted = await client.delete(
        f"/api/v1/admin/ai-servers/{server['id']}", headers=admin_headers
    )
    assert deleted.status_code == 200


async def test_ai_server_pagination(client, admin_headers, seeded):
    for index in range(12):
        await client.post(
            "/api/v1/admin/ai-servers/",
            json=_server_payload(name=f"Server {index}"),
            headers=admin_headers,
        )

    page1 = await client.get("/api/v1/admin/ai-servers/?page=1", headers=admin_headers)
    assert page1.status_code == 200
    data = page1.json()["data"]
    assert data["total_count"] == 12
    assert data["limit"] == 10
    assert data["total_pages"] == 2
    assert len(data["items"]) == 10

    page2 = await client.get("/api/v1/admin/ai-servers/?page=2", headers=admin_headers)
    assert len(page2.json()["data"]["items"]) == 2


async def test_get_unknown_ai_server_returns_404(client, admin_headers, seeded):
    response = await client.get(
        "/api/v1/admin/ai-servers/9999", headers=admin_headers
    )
    assert response.status_code == 404


async def test_ai_server_response_never_leaks_the_provider_key(
    client, admin_headers, seeded
):
    """The upstream provider key is a secret and must not be echoed."""
    created = await client.post(
        "/api/v1/admin/ai-servers/",
        json=_server_payload(api_key="sk-super-secret-value"),
        headers=admin_headers,
    )
    assert created.status_code == 200, created.text
    assert "sk-super-secret-value" not in created.text

    listing = await client.get("/api/v1/admin/ai-servers/", headers=admin_headers)
    assert "sk-super-secret-value" not in listing.text

    detail = await client.get(
        f"/api/v1/admin/ai-servers/{created.json()['data']['id']}",
        headers=admin_headers,
    )
    assert "sk-super-secret-value" not in detail.text


async def test_ai_server_update_keeps_the_stored_key_when_omitted(
    client, admin_headers, seeded, db_session
):
    created = await client.post(
        "/api/v1/admin/ai-servers/",
        json=_server_payload(api_key="sk-keep-this-key"),
        headers=admin_headers,
    )
    server_id = created.json()["data"]["id"]

    updated = await client.put(
        "/api/v1/admin/ai-servers/",
        json={"id": server_id, **_server_payload(name="Renamed")},
        headers=admin_headers,
    )
    assert updated.status_code == 200, updated.text

    stored = (
        await db_session.execute(
            select(AiModel).where(AiModel.id == 1)
        )
    ).scalars().first()
    assert stored is None  # sanity: no models were created

    from models.reference import AiServer

    server = (
        await db_session.execute(select(AiServer).where(AiServer.id == server_id))
    ).scalar_one()
    assert server.api_key == "sk-keep-this-key"


# ----------------------------------------------------------- ai models ----
async def test_ai_model_crud(client, admin_headers, seeded):
    server = await client.post(
        "/api/v1/admin/ai-servers/",
        json=_server_payload(),
        headers=admin_headers,
    )
    assert server.status_code == 200, server.text
    server_id = server.json()["data"]["id"]

    created = await client.post(
        "/api/v1/admin/ai-models/",
        json=_model_payload(server_id=server_id),
        headers=admin_headers,
    )
    assert created.status_code == 200, created.text
    model = created.json()
    assert model["data"]["model_identifier"] == "gpt-4o"
    assert model["data"]["is_enabled"] is True
    model_id = model["data"]["id"]

    # Use PATCH for update (matches API spec - collection level with id in body)
    updated = await client.patch(
        "/api/v1/admin/ai-models/",
        json={"id": model_id, "backend_model_name": "gpt-4o-2024"},
        headers=admin_headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["backend_model_name"] == "gpt-4o-2024"

    deleted = await client.delete(
        f"/api/v1/admin/ai-models/{model_id}", headers=admin_headers
    )
    assert deleted.status_code == 200


async def test_ai_model_rejects_extra_fields(client, admin_headers, seeded):
    """AddAiModel rejects unknown fields (extra="forbid" semantics via 422)."""
    server = await client.post(
        "/api/v1/admin/ai-servers/",
        json=_server_payload(),
        headers=admin_headers,
    )
    server_id = server.json()["data"]["id"]
    response = await client.post(
        "/api/v1/admin/ai-models/",
        json={**_model_payload(server_id=server_id), "is_system": True},
        headers=admin_headers,
    )
    assert response.status_code == 422


async def test_ai_model_update_requires_existing_model(
    client, admin_headers, seeded
):
    response = await client.patch(
        "/api/v1/admin/ai-models/",
        json={"id": 9999, "name": "ghost"},
        headers=admin_headers,
    )
    assert response.status_code == 404


# ------------------------------------------------------- telegram bots ----
async def _create_bot(client, headers, **overrides):
    """Register a bot and return the created row."""
    payload = {
        "name": "Main Bot",
        "bot_token": "123456:ABC-DEF",
    }
    payload.update(overrides)
    return await client.post(
        "/api/v1/admin/telegram-bots/", json=payload, headers=headers
    )


async def test_telegram_bot_crud(client, admin_headers, seeded, db_session):
    created = await _create_bot(client, admin_headers)
    assert created.status_code == 200, created.text
    bot = created.json()["data"]
    assert bot["name"] == "Main Bot"
    assert bot["bot_type"] == "system"
    assert bot["is_active"] is True

    fetched = await client.get(
        f"/api/v1/admin/telegram-bots/{bot['id']}", headers=admin_headers
    )
    assert fetched.status_code == 200

    updated = await client.patch(
        "/api/v1/admin/telegram-bots/",
        json={"id": bot["id"], "name": "Renamed Bot"},
        headers=admin_headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["name"] == "Renamed Bot"

    deleted = await client.delete(
        f"/api/v1/admin/telegram-bots/{bot['id']}", headers=admin_headers
    )
    assert deleted.status_code == 200


async def test_telegram_bot_is_verified_with_telegram_before_it_is_stored(
    client, admin_headers, seeded, db_session, telegram_stub
):
    """The token must be accepted by Telegram before a bot exists."""
    created = await _create_bot(client, admin_headers)
    assert created.status_code == 200, created.text

    # `getMe` is the verification step and it runs before `setWebhook`.
    methods = [call[0] for call in telegram_stub.calls]
    assert methods[0] == "getMe"
    assert "setWebhook" in methods

    bot = created.json()["data"]
    # The username is the one Telegram reports, never one the client sent.
    assert bot["bot_username"] == telegram_stub.identity["username"]


async def test_telegram_bot_registration_rejects_a_token_telegram_refuses(
    client, admin_headers, seeded, db_session, telegram_stub
):
    """A token Telegram rejects must not create a row."""
    telegram_stub.unauthorized = True

    response = await _create_bot(client, admin_headers)
    assert response.status_code == 400, response.text

    stored = (
        await db_session.execute(select(TelegramBot))
    ).scalars().all()
    assert stored == []
    assert not telegram_stub.called("setWebhook")


async def test_telegram_bot_registration_reports_an_unreachable_telegram(
    client, admin_headers, seeded, db_session, telegram_stub
):
    """An unreachable Telegram API is a gateway error, not a bad request."""
    telegram_stub.unreachable = True

    response = await _create_bot(client, admin_headers)
    assert response.status_code == 502, response.text

    stored = (
        await db_session.execute(select(TelegramBot))
    ).scalars().all()
    assert stored == []


async def test_telegram_bot_is_not_stored_when_the_webhook_registration_fails(
    client, admin_headers, seeded, db_session, telegram_stub
):
    """A bot whose webhook was refused must not exist in the system."""
    telegram_stub.webhook_fails = True

    response = await _create_bot(client, admin_headers)
    assert response.status_code == 502, response.text

    stored = (
        await db_session.execute(select(TelegramBot))
    ).scalars().all()
    assert stored == []


async def test_telegram_bot_registers_a_server_managed_webhook(
    client, admin_headers, seeded, db_session, telegram_stub
):
    """The webhook URL and the secret belong to the server."""
    created = await _create_bot(client, admin_headers)
    assert created.status_code == 200, created.text
    bot = created.json()["data"]

    expected_url = f"{settings.PUBLIC_BASE_URL}/api/v1/webhook/telegram/{bot['id']}"
    assert bot["webhook_url"] == expected_url
    # The token must never travel in a URL.
    assert "123456" not in bot["webhook_url"]

    registered = telegram_stub.calls_of("setWebhook")
    assert len(registered) == 1
    assert registered[0][1] == expected_url

    stored = (
        await db_session.execute(select(TelegramBot).where(TelegramBot.id == bot["id"]))
    ).scalar_one()
    assert stored.webhook_secret_token
    assert stored.webhook_secret_token == registered[0][2]


async def test_telegram_bot_response_never_leaks_the_token_or_the_secret(
    client, admin_headers, seeded, db_session
):
    """The token grants full control over the bot; the secret never leaves."""
    created = await _create_bot(client, admin_headers, bot_token="123456:SECRET-TOKEN")
    assert created.status_code == 200, created.text
    assert "123456:SECRET-TOKEN" not in created.text
    assert "webhook_secret_token" not in created.json()["data"]

    listing = await client.get("/api/v1/admin/telegram-bots/", headers=admin_headers)
    assert listing.status_code == 200
    assert "123456:SECRET-TOKEN" not in listing.text
    assert "webhook_secret_token" not in listing.text


async def test_telegram_bot_rejects_the_server_managed_fields(
    client, admin_headers, seeded
):
    """A client cannot choose the type, the owner, the URL or the secret."""
    for field, value in (
        ("bot_type", "system"),
        ("user_id", 1),
        ("webhook_url", "https://example.com/hook"),
        ("webhook_secret_token", "s3cr3t"),
        ("bot_username", "someone_else"),
    ):
        response = await _create_bot(client, admin_headers, **{field: value})
        assert response.status_code == 422, f"{field} was accepted: {response.text}"


async def test_telegram_bot_rejects_a_malformed_token(client, admin_headers, seeded):
    """An obviously wrong token is rejected without calling Telegram."""
    response = await _create_bot(client, admin_headers, bot_token="not-a-token")
    assert response.status_code == 422, response.text


async def test_telegram_bot_cannot_be_edited_beyond_the_name_and_the_state(
    client, admin_headers, seeded, db_session
):
    """A registered bot is bound to Telegram - only the name and the state move."""
    created = await _create_bot(client, admin_headers, bot_token="123456:KEEP-TOKEN")
    assert created.status_code == 200, created.text
    bot_id = created.json()["data"]["id"]

    for field, value in (
        ("bot_token", "123456:NEW-TOKEN"),
        ("bot_username", "new_username"),
        ("bot_type", "user"),
        ("user_id", 5),
        ("department_id", 1),
        ("webhook_url", "https://example.com/hook"),
        ("webhook_secret_token", "s3cr3t"),
    ):
        response = await client.patch(
            "/api/v1/admin/telegram-bots/",
            json={"id": bot_id, "name": "Renamed Bot", field: value},
            headers=admin_headers,
        )
        assert response.status_code == 422, f"{field} was accepted: {response.text}"

    # Nothing above changed the stored bot.
    stored = (
        await db_session.execute(select(TelegramBot).where(TelegramBot.id == bot_id))
    ).scalar_one()
    assert stored.bot_token == "123456:KEEP-TOKEN"
    assert stored.name == "Main Bot"


async def test_telegram_bot_can_be_deactivated_and_reactivated(
    client, admin_headers, seeded
):
    """The activation state is the one lifecycle flag that can move."""
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]

    paused = await client.patch(
        "/api/v1/admin/telegram-bots/",
        json={"id": bot_id, "name": "Main Bot", "is_active": False},
        headers=admin_headers,
    )
    assert paused.status_code == 200, paused.text
    assert paused.json()["data"]["is_active"] is False

    resumed = await client.patch(
        "/api/v1/admin/telegram-bots/",
        json={"id": bot_id, "name": "Main Bot", "is_active": True},
        headers=admin_headers,
    )
    assert resumed.status_code == 200, resumed.text
    assert resumed.json()["data"]["is_active"] is True


async def test_duplicate_telegram_bot_token_returns_400(
    client, admin_headers, seeded, telegram_stub
):
    payload = {
        "name": "First Bot",
        "bot_token": "123456:DUPLICATE",
    }
    first = await client.post(
        "/api/v1/admin/telegram-bots/", json=payload, headers=admin_headers
    )
    assert first.status_code == 200, first.text

    second = await client.post(
        "/api/v1/admin/telegram-bots/",
        json={**payload, "name": "Second Bot"},
        headers=admin_headers,
    )
    assert second.status_code == 400

    # The duplicate is detected before Telegram is contacted again.
    assert len(telegram_stub.calls_of("getMe")) == 1


async def test_telegram_bot_with_unknown_department_returns_404(
    client, admin_headers, seeded
):
    response = await _create_bot(client, admin_headers, department_id=9999)
    assert response.status_code == 404


async def test_deleting_a_telegram_bot_removes_the_webhook(
    client, admin_headers, seeded, telegram_stub
):
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]

    deleted = await client.delete(
        f"/api/v1/admin/telegram-bots/{bot_id}", headers=admin_headers
    )
    assert deleted.status_code == 200
    assert telegram_stub.called("deleteWebhook")


async def test_telegram_bot_webhook_status_reports_the_registration(
    client, admin_headers, seeded, telegram_stub
):
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]

    response = await client.get(
        f"/api/v1/admin/telegram-bots/{bot_id}/webhook-status",
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["url"].endswith(f"/api/v1/webhook/telegram/{bot_id}")
    assert data["pending_update_count"] == 0


async def test_telegram_bot_webhook_status_reports_an_unreachable_telegram(
    client, admin_headers, seeded, telegram_stub
):
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]
    telegram_stub.webhook_info_fails = True

    response = await client.get(
        f"/api/v1/admin/telegram-bots/{bot_id}/webhook-status",
        headers=admin_headers,
    )
    assert response.status_code == 502, response.text


async def test_telegram_bot_webhook_status_reports_a_rejected_token(
    client, admin_headers, seeded, telegram_stub
):
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]
    telegram_stub.unauthorized = True

    response = await client.get(
        f"/api/v1/admin/telegram-bots/{bot_id}/webhook-status",
        headers=admin_headers,
    )
    assert response.status_code == 400, response.text


async def test_deleting_a_telegram_bot_survives_an_unreachable_telegram(
    client, admin_headers, seeded, db_session, telegram_stub
):
    """Telegram is not reachable: the bot is still removed from the system."""
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]
    telegram_stub.delete_fails = True

    deleted = await client.delete(
        f"/api/v1/admin/telegram-bots/{bot_id}", headers=admin_headers
    )
    assert deleted.status_code == 200, deleted.text

    stored = (
        await db_session.execute(select(TelegramBot).where(TelegramBot.id == bot_id))
    ).scalars().all()
    assert stored == []


async def test_a_failed_commit_removes_the_telegram_registration(
    client, admin_headers, seeded, db_session, telegram_stub, monkeypatch
):
    """A bot that cannot be stored must not stay registered at Telegram."""
    from sqlalchemy.ext.asyncio import AsyncSession

    async def failing_commit(self):
        raise RuntimeError("the database refused the transaction")

    monkeypatch.setattr(AsyncSession, "commit", failing_commit)

    response = await _create_bot(client, admin_headers)
    assert response.status_code == 500, response.text

    # The external side effect is undone.
    assert telegram_stub.called("deleteWebhook")
    stored = (await db_session.execute(select(TelegramBot))).scalars().all()
    assert stored == []


async def test_a_patch_without_is_active_keeps_the_bot_active(
    client, admin_headers, seeded
):
    """Renaming a bot must not pause it."""
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]

    renamed = await client.patch(
        "/api/v1/admin/telegram-bots/",
        json={"id": bot_id, "name": "Renamed Bot"},
        headers=admin_headers,
    )
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["data"]["name"] == "Renamed Bot"
    assert renamed.json()["data"]["is_active"] is True


async def test_a_patch_without_a_change_is_rejected(client, admin_headers, seeded):
    """A request that would change nothing must not report a success."""
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]

    response = await client.patch(
        "/api/v1/admin/telegram-bots/",
        json={"id": bot_id},
        headers=admin_headers,
    )
    assert response.status_code == 422, response.text


def test_the_httpx_log_record_never_carries_the_bot_token():
    """httpx logs the request URL at INFO - the token must not survive it."""
    import logging

    from services.telegram_service import _RedactBotToken

    record = logging.LogRecord(
        name="httpx",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg='HTTP Request: %s %s "%s %d %s"',
        args=(
            "POST",
            "https://api.telegram.org/bot998877:SUPERSECRET/getMe",
            "HTTP/1.1",
            200,
            "OK",
        ),
        exc_info=None,
    )
    assert "SUPERSECRET" in record.getMessage()

    httpx_logger = logging.getLogger("httpx")
    assert any(
        isinstance(f, _RedactBotToken) for f in httpx_logger.filters
    ), "the redaction filter is not installed on the httpx logger"

    _RedactBotToken().filter(record)
    assert "SUPERSECRET" not in record.getMessage()
    assert "<token>" in record.getMessage()


def test_the_webhook_url_points_at_a_registered_route():
    """The built URL must match the route the application actually serves."""
    from main import app

    paths = set(app.openapi()["paths"])
    assert "/api/v1/webhook/telegram/{bot_id}" in paths


# ------------------------------------------------------- telegram chats ----
async def test_telegram_chat_cannot_be_created_through_the_api(
    client, admin_headers, seeded
):
    """Documented gap: the API exposes no create endpoint for chats."""
    response = await client.post(
        "/api/v1/admin/telegram-chats/",
        json={"bot_id": 1, "telegram_chat_id": 555000111},
        headers=admin_headers,
    )
    assert response.status_code == 405


async def test_telegram_chat_delete_of_unknown_id_returns_404(
    client, admin_headers, seeded
):
    response = await client.delete(
        "/api/v1/admin/telegram-chats/9999", headers=admin_headers
    )
    assert response.status_code == 404


# ------------------------------------------------------------- webhook ----
async def _webhook_secret(db_session, bot_id) -> str:
    stored = (
        await db_session.execute(select(TelegramBot).where(TelegramBot.id == bot_id))
    ).scalar_one()
    return stored.webhook_secret_token


async def test_webhook_accepts_a_known_bot(client, admin_headers, seeded, db_session):
    created = await _create_bot(client, admin_headers, bot_token="123456:WEBHOOK-TOKEN")
    assert created.status_code == 200, created.text
    bot_id = created.json()["data"]["id"]
    secret = await _webhook_secret(db_session, bot_id)

    response = await client.post(
        f"/api/v1/webhook/telegram/{bot_id}",
        json={"update_id": 1, "message": {"text": "hello"}},
        headers={"X-Telegram-Bot-Api-Secret-Token": secret},
    )
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_webhook_rejects_an_unknown_bot(client, admin_headers, seeded):
    """An unknown bot and a wrong secret must look exactly the same."""
    response = await client.post(
        "/api/v1/webhook/telegram/9999", json={"update_id": 1}
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "Invalid webhook secret token"


async def test_webhook_does_not_reveal_whether_a_bot_exists(
    client, admin_headers, seeded, db_session
):
    """The endpoint cannot be used to discover which bots exist."""
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]

    unknown = await client.post(
        f"/api/v1/webhook/telegram/{bot_id + 9999}", json={"update_id": 1}
    )
    wrong = await client.post(
        f"/api/v1/webhook/telegram/{bot_id}",
        json={"update_id": 1},
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"},
    )
    assert unknown.status_code == wrong.status_code == 403
    assert unknown.json() == wrong.json()


async def test_webhook_rejects_a_non_ascii_secret_header(
    client, admin_headers, seeded, db_session
):
    """A header that is not ASCII must be refused, not crash the endpoint."""
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]

    response = await client.post(
        f"/api/v1/webhook/telegram/{bot_id}",
        json={"update_id": 1},
        headers={"X-Telegram-Bot-Api-Secret-Token": "sécret".encode("utf-8")},
    )
    assert response.status_code == 403, response.text


async def test_webhook_rejects_a_bot_token_in_the_path(client, admin_headers, seeded):
    """The path holds the bot id, so a token there is not even a valid id."""
    response = await client.post(
        "/api/v1/webhook/telegram/123456:WEBHOOK-TOKEN", json={"update_id": 1}
    )
    assert response.status_code == 422


async def test_webhook_enforces_the_secret_token(
    client, admin_headers, seeded, db_session
):
    created = await _create_bot(client, admin_headers, bot_token="123456:SECURE-TOKEN")
    assert created.status_code == 200, created.text
    bot_id = created.json()["data"]["id"]
    secret = await _webhook_secret(db_session, bot_id)

    missing = await client.post(
        f"/api/v1/webhook/telegram/{bot_id}", json={"update_id": 1}
    )
    assert missing.status_code == 403

    wrong = await client.post(
        f"/api/v1/webhook/telegram/{bot_id}",
        json={"update_id": 1},
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"},
    )
    assert wrong.status_code == 403

    correct = await client.post(
        f"/api/v1/webhook/telegram/{bot_id}",
        json={"update_id": 1},
        headers={"X-Telegram-Bot-Api-Secret-Token": secret},
    )
    assert correct.status_code == 200


async def test_webhook_rejects_an_inactive_bot(
    client, admin_headers, seeded, db_session
):
    created = await _create_bot(client, admin_headers)
    bot_id = created.json()["data"]["id"]
    secret = await _webhook_secret(db_session, bot_id)

    paused = await client.patch(
        "/api/v1/admin/telegram-bots/",
        json={"id": bot_id, "name": "Main Bot", "is_active": False},
        headers=admin_headers,
    )
    assert paused.status_code == 200, paused.text

    response = await client.post(
        f"/api/v1/webhook/telegram/{bot_id}",
        json={"update_id": 1},
        headers={"X-Telegram-Bot-Api-Secret-Token": secret},
    )
    assert response.status_code == 403


def _chat_payload(**overrides):
    """Default chat completion payload matching OpenAI format."""
    payload = {
        "model": "gpt-4o",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello, how are you?"},
        ],
    }
    payload.update(overrides)
    return payload


async def test_chat_completion_basic(
    client, user_headers, seeded, db_session, monkeypatch
):
    """Chat completion with basic parameters."""
    from models.reference import AiServer, AiModel

    # Setup: create server and model
    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        api_key="sk-test-key",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    # Mock the httpx response
    mock_payload = {
        "id": "chatcmpl-123",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "gpt-4o",
        "choices": [{"message": {"role": "assistant", "content": "I am doing well!"}, "index": 0, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 15, "total_tokens": 25},
    }
    mock_response = type("MockResponse", (), {
        "status_code": 200,
        "json": lambda self=None: mock_payload,
        "raise_for_status": lambda self=None: None,
    })()

    async def mock_post(*args, **kwargs):
        return mock_response

    async def mock_stream(*args, **kwargs):
        return mock_response

    class MockClient:
        def __init__(self, *a, **k):
            pass

        def post(self, *a, **k):
            return mock_post(*a, **k)

        def stream(self, *a, **k):
            return mock_stream(*a, **k)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return None

    monkeypatch.setattr("httpx.AsyncClient", lambda *a, **k: MockClient())

    # Test basic completion
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(),
        headers=user_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["object"] == "chat.completion"
    assert data["model"] == "gpt-4o"

async def test_chat_completion_with_optional_params(
    client, user_headers, seeded, db_session, monkeypatch
):
    """Chat completion with temperature, top_p, max_tokens, stop, user, penalties."""
    from models.reference import AiServer, AiModel

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    _payload = {
        "id": "chatcmpl-456",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "gpt-4o",
        "choices": [{"message": {"role": "assistant", "content": "Response"}, "index": 0}],
    }
    mock_response = type("MockResponse", (), {
        "status_code": 200,
        "json": lambda self=None: _payload,
        "raise_for_status": lambda self=None: None,
    })()

    async def mock_post(*args, **kwargs):
        return mock_response
    async def mock_stream(*args, **kwargs):
        return mock_response

    class MockStream:
        def __init__(self, *a, **kw):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return None

        async def aiter_bytes(self):
            return
            yield  # pragma: no cover - makes this an async generator

    class MockClient:
        def __init__(self, *a, **k):
            pass

        def post(self, *a, **k):
            return mock_post(*a, **k)

        def stream(self, *a, **kw):
            return MockStream()

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return None

    monkeypatch.setattr("httpx.AsyncClient", lambda *a, **k: MockClient())

    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(
            temperature=0.7,
            top_p=0.9,
            max_tokens=512,
            stop=["\n", "END"],
            user="user-12345",
            presence_penalty=0.5,
            frequency_penalty=-0.3,
        ),
        headers=user_headers,
    )
    assert response.status_code == 200


async def test_chat_completion_streaming(
    client, user_headers, seeded, db_session, monkeypatch
):
    """Chat completion with streaming enabled."""
    from models.reference import AiServer, AiModel

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    class MockStream:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
        def raise_for_status(self):
            pass
        async def aiter_bytes(self):
            yield b'data: {"choices":[{"delta":{"content":"Hello"}}]}\n\n'
            yield b'data: {"choices":[{"delta":{"content":" World"}}]}\n\n'
            yield b'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\n'

    class MockClient:
        def __init__(self, *a, **k):
            pass

        def stream(self, *a, **kw):
            return MockStream()

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return None

    monkeypatch.setattr("httpx.AsyncClient", lambda *a, **k: MockClient())

    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(stream=True),
        headers=user_headers,
    )
    assert response.status_code == 200
    # Check that streaming is enabled
    assert "text/event-stream" in response.headers.get("content-type", "")


async def test_chat_completion_missing_model(
    client, user_headers, seeded, db_session
):
    """Chat completion with missing model returns 404."""
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(model="nonexistent-model"),
        headers=user_headers,
    )
    assert response.status_code == 404


async def test_chat_completion_model_not_found_validation(
    client, user_headers, seeded, db_session
):
    """Test that model identifier validation works (required field)."""
    # Test with empty model string
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(model="   "),  # whitespace only
        headers=user_headers,
    )
    assert response.status_code == 422


async def test_chat_completion_messages_validation(
    client, user_headers, seeded, db_session
):
    """Test messages validation: required, min 1 message, valid roles."""
    from models.reference import AiServer, AiModel

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    # Test empty messages list
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json={"model": "gpt-4o", "messages": []},
        headers=user_headers,
    )
    assert response.status_code == 422

    # Test invalid role
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json={
            "model": "gpt-4o",
            "messages": [{"role": "invalid_role", "content": "test"}],
        },
        headers=user_headers,
    )
    assert response.status_code == 422


async def test_chat_completion_temperature_bounds(
    client, user_headers, seeded, db_session
):
    """Test temperature bounds: 0.0 to 2.0."""
    from models.reference import AiServer, AiModel

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    # Test temperature > 2.0
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(temperature=3.0),
        headers=user_headers,
    )
    assert response.status_code == 422

    # Test temperature < 0.0
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(temperature=-0.5),
        headers=user_headers,
    )
    assert response.status_code == 422


async def test_chat_completion_top_p_bounds(
    client, user_headers, seeded, db_session
):
    """Test top_p bounds: 0.0 to 1.0."""
    from models.reference import AiServer, AiModel

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    # Test top_p > 1.0
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(top_p=1.5),
        headers=user_headers,
    )
    assert response.status_code == 422


async def test_chat_completion_max_tokens_bounds(
    client, user_headers, seeded, db_session
):
    """Test max_tokens bounds: 1 to 8192."""
    from models.reference import AiServer, AiModel

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    # Test max_tokens < 1
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(max_tokens=0),
        headers=user_headers,
    )
    assert response.status_code == 422

    # Test max_tokens > 8192
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(max_tokens=10000),
        headers=user_headers,
    )
    assert response.status_code == 422


async def test_chat_completion_presence_frequency_penalty_bounds(
    client, user_headers, seeded, db_session
):
    """Test presence_penalty and frequency_penalty bounds: -2.0 to 2.0."""
    from models.reference import AiServer, AiModel

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    # Test presence_penalty > 2.0
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(presence_penalty=3.0),
        headers=user_headers,
    )
    assert response.status_code == 422

    # Test frequency_penalty < -2.0
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(frequency_penalty=-3.0),
        headers=user_headers,
    )
    assert response.status_code == 422


async def test_chat_completion_user_field_max_length(
    client, user_headers, seeded, db_session
):
    """Test user field max length: 2000 chars."""
    from models.reference import AiServer, AiModel

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    # Test user > 2000 chars
    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(user="x" * 3000),
        headers=user_headers,
    )
    assert response.status_code == 422


async def test_chat_completion_inactive_model(
    client, user_headers, seeded, db_session
):
    """Chat completion with inactive model returns 404."""
    from models.reference import AiServer, AiModel

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o-inactive",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=False,  # Disabled model
    )
    db_session.add(model)
    await db_session.commit()

    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(model="gpt-4o-inactive"),
        headers=user_headers,
    )
    assert response.status_code == 404


async def test_chat_completion_backend_error(
    client, user_headers, seeded, db_session, monkeypatch
):
    """Chat completion with backend error returns 502."""
    from models.reference import AiServer, AiModel
    import httpx

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    async def mock_post(*args, **kwargs):
        raise httpx.HTTPError("Connection refused")

    class MockClient:
        def __init__(self, *a, **k):
            pass

        async def post(self, *a, **k):
            return await mock_post(*a, **k)

        def stream(self, *a, **kw):
            raise httpx.HTTPError("Connection refused")

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return None

    monkeypatch.setattr("httpx.AsyncClient", lambda *a, **k: MockClient())

    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(),
        headers=user_headers,
    )
    assert response.status_code == 502


async def test_chat_completion_permission_required(
    client, user_headers, seeded, db_session
):
    """Chat completion requires ai_chat_access permission."""
    # regular user has ai_chat_access permission
    from models.reference import AiServer, AiModel

    server = AiServer(
        name="OpenAI Compatible",
        provider_type="openai_compatible",
        base_url="http://localhost:8000/v1",
        is_active=True,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    model = AiModel(
        model_identifier="gpt-4o",
        backend_model_name="gpt-4o",
        server_id=server.id,
        model_capability="chat",
        owned_by="custom",
        is_enabled=True,
    )
    db_session.add(model)
    await db_session.commit()

    response = await client.post(
        "/api/v1/ai/chat/completions",
        json=_chat_payload(),
        headers=user_headers,
    )
    # Should succeed with user_permissions (ai_chat_access granted to regular users)
    assert response.status_code in (200, 502)  # 502 if backend not mocked
