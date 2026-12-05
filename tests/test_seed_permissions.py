"""The permission seed helper must be idempotent and fill only the gap.

The permission table is read-only through the API, so the only writer is
the seed (``services.initial_data.upsert_permissions``, used by the startup
lifespan and by ``scripts.seed_permissions``). These checks live outside
the dashboard test module because the dashboard endpoint itself is
temporarily out of service; the seed helper does not depend on it.
"""

from sqlalchemy import select, update

from core.permissions import ALL_PERMISSION_CODES
from models.reference import Permission
from services.initial_data import upsert_permissions


async def test_seed_permissions_is_idempotent(db_session):
    inserted, refreshed = await upsert_permissions(db_session)
    await db_session.commit()
    assert set(inserted) == set(ALL_PERMISSION_CODES)

    inserted_again, refreshed_again = await upsert_permissions(db_session)
    await db_session.commit()
    assert inserted_again == []
    assert refreshed_again == 0


async def test_seed_permissions_fills_only_the_gap(db_session, seeded):
    await db_session.execute(
        Permission.__table__.delete().where(
            Permission.backend_code == "dashboard_view"
        )
    )
    await db_session.commit()

    inserted, _ = await upsert_permissions(db_session)
    await db_session.commit()
    assert inserted == ["dashboard_view"]


async def test_seed_permissions_refreshes_display_names(db_session, seeded):
    """A stale display name is corrected on the next run, not left behind."""
    await db_session.execute(
        update(Permission)
        .where(Permission.backend_code == "ai_server_update")
        .values(display_name="Ai Server Update")
    )
    await db_session.commit()

    inserted, refreshed = await upsert_permissions(db_session)
    await db_session.commit()

    assert inserted == []
    assert refreshed == 1
    row = await db_session.scalar(
        select(Permission).where(
            Permission.backend_code == "ai_server_update"
        )
    )
    assert row.display_name == "AI Server Update"
