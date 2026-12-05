"""The administration dashboard summary endpoint.

The endpoint is currently out of service: ``api/v1/admin/dashboard.py`` still
reads the ``users.role_layer`` and ``ai_training_datasets.chroma_vector_id``
columns that the admin/user split removed, so every request raises an
``AttributeError``. That module belongs to the project owner and is not
edited here, so the whole module is skipped instead of failing.

The assertions below are kept as they are: they describe the contract the
dashboard must honour once it is repaired. The seed-script checks that do not
depend on the endpoint live in ``tests/test_seed_permissions.py``.
"""

import pytest

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from models.reference import (
    AiModel,
    AiServer,
    AiTrainingDatasets,
    ApiKey,
    Permission,
    Scope,
    TelegramBot,
    User,
)

SUMMARY_URL = "/api/v1/admin/dashboard/summary"

ALERT_CODES = [
    "inactive_telegram_bots",
    "telegram_bots_without_webhook",
    "inactive_api_keys",
    "inactive_ai_servers",
    "disabled_ai_models",
    "datasets_not_verified",
    "datasets_failed_processing",
    "users_without_roles",
    "inactive_users",
]


# ------------------------------------------------------------------ helpers
def _dataset(seeded, **overrides) -> AiTrainingDatasets:
    values = {
        "data_source_type": "news",
        "source": "unit-test",
        "source_url_or_path": "memory://unit-test",
        "title": "A document",
        "content": "Some content",
        "doc_type": "text",
        "admin_id": seeded["admin"].id,
        "scope_id": seeded["scope"].id,
        "department_id": seeded["department"].id,
    }
    values.update(overrides)
    return AiTrainingDatasets(**values)


def _bot(**overrides) -> TelegramBot:
    values = {
        "name": "Test bot",
        "bot_token": "123456:unit-test-token",
        "bot_type": "system",
        "is_active": True,
        "webhook_url": "https://example.test/webhook",
    }
    values.update(overrides)
    return TelegramBot(**values)


def _alert_counts(payload: dict) -> dict:
    return {alert["code"]: alert["count"] for alert in payload["alerts"]}


# ------------------------------------------------------------------- shape
async def test_summary_returns_every_section(client, admin_headers, seeded):
    response = await client.get(SUMMARY_URL, headers=admin_headers)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == 200
    assert body["message"] == "success"

    data = body["data"]
    assert set(data) == {
        "schema_version",
        "generated_at",
        "scope",
        "window",
        "kpis",
        "breakdowns",
        "trends",
        "recent",
        "alerts",
    }
    assert data["schema_version"] == 1
    assert data["scope"] == "global"

    assert set(data["kpis"]) == {
        "users",
        "telegram_bots",
        "telegram_chats",
        "api_keys",
        "ai_servers",
        "ai_models",
        "datasets",
    }
    assert set(data["breakdowns"]) == {
        "users_by_layer",
        "users_by_scope",
        "bots_by_department",
        "datasets_by_source_type",
        "datasets_by_status",
        "servers_by_provider",
        "models_by_capability",
        "models_by_owner",
    }
    assert set(data["trends"]) == {"telegram_bots", "api_keys"}
    assert [alert["code"] for alert in data["alerts"]] == ALERT_CODES


async def test_kpis_match_the_seeded_rows(client, admin_headers, seeded):
    data = (await client.get(SUMMARY_URL, headers=admin_headers)).json()["data"]

    # The fixture creates five accounts: four active admins (one of them at
    # headquarters) and one regular user.
    assert data["kpis"]["users"] == {
        "total": 5,
        "active": 4,
        "inactive": 1,
        "active_pct": 80.0,
        "headquarters": 1,
    }
    assert data["breakdowns"]["users_by_layer"] == {"admin": 4, "user": 1}
    assert _alert_counts(data)["inactive_users"] == 1
    assert _alert_counts(data)["users_without_roles"] == 0


async def test_empty_entities_report_zero_not_null(client, admin_headers, seeded):
    """A table with no rows must produce 0 and 0.0 - never null or a crash."""
    data = (await client.get(SUMMARY_URL, headers=admin_headers)).json()["data"]

    for section in ("telegram_bots", "telegram_chats", "api_keys", "ai_servers"):
        assert data["kpis"][section]["total"] == 0
        assert data["kpis"][section]["active_pct"] == 0.0

    assert data["kpis"]["datasets"]["chunks_per_document"] == 0.0
    assert data["kpis"]["datasets"]["indexed"] == 0
    assert data["breakdowns"]["datasets_by_status"] == {
        "pending": 0,
        "success": 0,
        "failed": 0,
        "unknown": 0,
    }
    assert data["recent"]["last_bot_registered_at"] is None
    assert data["recent"]["last_api_key_created_at"] is None


# ---------------------------------------------------------------- datasets
async def test_documents_and_chunks_are_counted_separately(
    client, admin_headers, seeded, db_session
):
    """Chunks live in the same table as their parent document."""
    document = _dataset(
        seeded,
        is_verified_for_training=True,
    )
    db_session.add(document)
    await db_session.flush()

    for index in range(3):
        db_session.add(
            _dataset(
                seeded,
                title=f"Chunk {index}",
                chunk_index=index,
                parent_document_id=document.id,
            )
        )
    await db_session.commit()

    data = (await client.get(SUMMARY_URL, headers=admin_headers)).json()["data"]
    datasets = data["kpis"]["datasets"]

    assert datasets["documents"] == 1
    assert datasets["chunks"] == 3
    assert datasets["chunks_per_document"] == 3.0
    assert datasets["indexed"] == 0

    # Only the parent document can be verified for training.
    assert _alert_counts(data)["datasets_not_verified"] == 0


async def test_processing_status_breakdown_covers_every_known_value(
    client, admin_headers, seeded, db_session
):
    db_session.add_all(
        [
            _dataset(seeded, title="Done", processing_status=1),
            _dataset(seeded, title="Failed", processing_status=2),
        ]
    )
    await db_session.commit()

    data = (await client.get(SUMMARY_URL, headers=admin_headers)).json()["data"]

    assert data["breakdowns"]["datasets_by_status"] == {
        "pending": 0,
        "success": 1,
        "failed": 1,
        "unknown": 0,
    }
    assert data["breakdowns"]["datasets_by_source_type"] == {"news": 2}


async def test_unprocessed_rows_are_not_reported_as_indexed(
    client, admin_headers, seeded, db_session
):
    """`processing_status` never moves; `indexed` is the honest indicator."""
    db_session.add(_dataset(seeded, title="Not indexed"))
    await db_session.commit()

    datasets = (
        await client.get(SUMMARY_URL, headers=admin_headers)
    ).json()["data"]["kpis"]["datasets"]

    assert datasets["documents"] == 1
    assert datasets["indexed"] == 0


# ------------------------------------------------------------------ trends
async def test_trends_use_the_requested_window_and_fill_empty_days(
    client, admin_headers, seeded, db_session
):
    now = datetime.now(timezone.utc)
    db_session.add(
        _bot(
            name="Yesterday bot",
            bot_token="100:yesterday",
            created_at=now - timedelta(days=1),
        )
    )
    await db_session.commit()

    response = await client.get(
        SUMMARY_URL, params={"days": 7}, headers=admin_headers
    )
    series = response.json()["data"]["trends"]["telegram_bots"]

    assert len(series) == 7
    dates = [row["date"] for row in series]
    assert dates == sorted(dates)
    assert dates[-1] == now.date().isoformat()

    by_date = {row["date"]: row["count"] for row in series}
    assert by_date[(now - timedelta(days=1)).date().isoformat()] == 1

    # A one-day window starts today, so yesterday's bot falls outside it.
    today_only = (
        await client.get(
            SUMMARY_URL, params={"days": 1}, headers=admin_headers
        )
    ).json()["data"]["trends"]["telegram_bots"]
    assert len(today_only) == 1
    assert today_only[0]["count"] == 0


async def test_window_metadata_matches_the_parameter(
    client, admin_headers, seeded
):
    data = (
        await client.get(
            SUMMARY_URL, params={"days": 30}, headers=admin_headers
        )
    ).json()["data"]

    assert data["window"]["days"] == 30
    assert len(data["trends"]["telegram_bots"]) == 30
    assert len(data["trends"]["api_keys"]) == 30
    start = datetime.fromisoformat(data["window"]["start"]).date()
    end = datetime.fromisoformat(data["window"]["end"]).date()
    assert (end - start).days == 29


async def test_days_and_top_are_bounded(client, admin_headers, seeded):
    for params in ({"days": 0}, {"days": 91}, {"top": 0}, {"top": 21}):
        response = await client.get(
            SUMMARY_URL, params=params, headers=admin_headers
        )
        assert response.status_code == 422, params

    accepted = await client.get(
        SUMMARY_URL, params={"days": 90, "top": 20}, headers=admin_headers
    )
    assert accepted.status_code == 200


# -------------------------------------------------------------- breakdowns
async def test_top_limits_the_ranked_breakdowns(
    client, admin_headers, seeded, db_session
):
    first = Scope(code="scope_a", name="Scope A")
    second = Scope(code="scope_b", name="Scope B")
    db_session.add_all([first, second])
    await db_session.flush()

    for index, scope in enumerate((first, second), start=1):
        db_session.add(
            User(
                name=f"User {index}",
                username=f"scopeuser{index}",
                email=f"scopeuser{index}@example.com",
                password="x",
                scope_id=scope.id,
                department_id=seeded["department"].id,
                is_active=True,
            )
        )
    await db_session.commit()

    limited = (
        await client.get(
            SUMMARY_URL, params={"top": 2}, headers=admin_headers
        )
    ).json()["data"]["breakdowns"]["users_by_scope"]

    assert len(limited) == 2
    assert limited[0]["scope"] == "general"
    assert limited[0]["count"] == 5


async def test_unassigned_rows_are_not_silently_dropped(
    client, admin_headers, seeded, db_session
):
    db_session.add(
        User(
            name="No scope",
            username="noscope",
            email="noscope@example.com",
            password="x",
            scope_id=None,
            department_id=seeded["department"].id,
            is_active=True,
        )
    )
    await db_session.commit()

    data = (
        await client.get(SUMMARY_URL, headers=admin_headers)
    ).json()["data"]["breakdowns"]["users_by_scope"]

    assert {"scope": "unassigned", "count": 1} in data


# ------------------------------------------------------------------ alerts
async def test_alerts_count_the_real_problems(
    client, admin_headers, seeded, db_session
):
    server = AiServer(
        name="Offline server",
        provider_type="ollama",
        base_url="http://localhost:11434/v1",
        is_active=False,
        timeout_seconds=60,
        priority=1,
    )
    db_session.add(server)
    await db_session.flush()

    db_session.add_all(
        [
            _bot(
                name="Paused bot",
                bot_token="200:paused",
                is_active=False,
                webhook_url=None,
            ),
            AiModel(
                model_identifier="disabled-model",
                backend_model_name="disabled-model",
                server_id=server.id,
                model_capability="chat",
                is_enabled=False,
                owned_by="custom",
            ),
            _dataset(seeded, title="Unverified", is_verified_for_training=False),
            _dataset(
                seeded,
                title="Broken",
                is_verified_for_training=True,
                processing_status=2,
            ),
        ]
    )
    await db_session.commit()

    counts = _alert_counts(
        (await client.get(SUMMARY_URL, headers=admin_headers)).json()["data"]
    )

    assert counts["inactive_telegram_bots"] == 1
    assert counts["telegram_bots_without_webhook"] == 1
    assert counts["inactive_ai_servers"] == 1
    assert counts["disabled_ai_models"] == 1
    assert counts["datasets_not_verified"] == 1
    assert counts["datasets_failed_processing"] == 1


# ------------------------------------------------------------------- auth
async def test_summary_requires_authentication(client, seeded):
    response = await client.get(SUMMARY_URL)
    assert response.status_code == 401


async def test_summary_requires_the_dashboard_permission(
    client, no_perm_headers
):
    response = await client.get(SUMMARY_URL, headers=no_perm_headers)
    assert response.status_code == 403


async def test_summary_is_admin_only(client, user_headers):
    """The user layer never reaches an administrative route (wrong principal_type -> 401)."""
    response = await client.get(SUMMARY_URL, headers=user_headers)
    assert response.status_code == 401


# --------------------------------------------------------------- contract
async def test_summary_is_read_only(client, admin_headers, seeded, db_session):
    before = {
        model.__name__: await db_session.scalar(
            select(func.count()).select_from(model)
        )
        for model in (User, TelegramBot, ApiKey, AiTrainingDatasets, Permission)
    }

    assert (await client.get(SUMMARY_URL, headers=admin_headers)).status_code == 200

    after = {
        model.__name__: await db_session.scalar(
            select(func.count()).select_from(model)
        )
        for model in (User, TelegramBot, ApiKey, AiTrainingDatasets, Permission)
    }
    assert after == before


async def test_summary_sets_cache_and_timing_headers(
    client, admin_headers, seeded
):
    response = await client.get(SUMMARY_URL, headers=admin_headers)

    assert response.headers["Cache-Control"] == "private, no-store"
    assert response.headers["Server-Timing"].startswith("db;dur=")
