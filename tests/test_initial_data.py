"""The startup seed: permissions, SUPER_ADMIN role and the system account.

The seed runs from ``main.lifespan`` on every start. These tests call
``services.initial_data.seed_initial_data`` directly, because the test client
does not execute the lifespan (see ``tests/conftest.py``).
"""

from sqlalchemy import func, select, update

from core.permissions import ALL_PERMISSION_CODES
from helper.utils import get_password_hash, verify_password
from models.reference import Admin, Permission, Role, admin_roles, role_permissions
from services.initial_data import (
    SUPER_ADMIN_KEY,
    SeedReport,
    format_seed_report,
    seed_initial_data,
)

CREDENTIALS = dict(
    admin_username="admin",
    admin_email="admin@example.com",
    admin_password="Admin@123",
    admin_name="Administrator",
)


async def _seed(db_session, **overrides):
    values = {**CREDENTIALS, **overrides}
    report = await seed_initial_data(db_session, **values)
    await db_session.commit()
    return report


async def test_first_run_creates_the_full_catalog(db_session):
    report = await _seed(db_session)

    assert isinstance(report, SeedReport)
    assert set(report.inserted_permissions) == set(ALL_PERMISSION_CODES)
    assert report.role_created is True
    assert report.admin_created is True

    stored = set(
        (await db_session.scalars(select(Permission.backend_code))).all()
    )
    assert stored == set(ALL_PERMISSION_CODES)

    # The retired write codes must never come back.
    assert "permission_create" not in stored
    assert "permission_delete" not in stored


async def test_first_run_creates_the_super_admin_role_with_every_permission(
    db_session,
):
    await _seed(db_session)

    role = await db_session.scalar(
        select(Role).where(Role.role_key == SUPER_ADMIN_KEY)
    )
    assert role is not None
    assert role.is_system is True
    assert role.is_protected is True

    linked = await db_session.scalar(
        select(func.count())
        .select_from(role_permissions)
        .where(role_permissions.c.role_id == role.id)
    )
    total_permissions = await db_session.scalar(
        select(func.count()).select_from(Permission)
    )
    assert linked == total_permissions


async def test_first_run_creates_exactly_one_system_admin(db_session):
    report = await _seed(db_session)

    admin = await db_session.scalar(select(Admin).where(Admin.is_system.is_(True)))
    assert admin is not None
    assert admin.id == report.admin_id
    assert admin.username == "admin"
    assert admin.email == "admin@example.com"
    assert admin.name == "Administrator"
    assert admin.is_protected is True
    assert verify_password("Admin@123", admin.password)

    count = await db_session.scalar(
        select(func.count()).select_from(Admin).where(Admin.is_system.is_(True))
    )
    assert count == 1

    # The account carries the system role.
    link = (
        await db_session.execute(
            select(admin_roles).where(admin_roles.c.admin_id == admin.id)
        )
    ).first()
    assert link is not None


async def test_second_run_is_idempotent(db_session):
    first = await _seed(db_session)
    second = await _seed(db_session)

    assert second.inserted_permissions == []
    assert second.refreshed_permissions == 0
    assert second.role_created is False
    assert second.permissions_linked == 0
    assert second.admin_created is False
    assert second.admin_id == first.admin_id

    assert (
        await db_session.scalar(
            select(func.count()).select_from(Role).where(Role.is_system.is_(True))
        )
        == 1
    )
    assert (
        await db_session.scalar(
            select(func.count()).select_from(Admin).where(Admin.is_system.is_(True))
        )
        == 1
    )


async def test_existing_password_is_never_overwritten(db_session):
    first = await _seed(db_session)

    admin = await db_session.get(Admin, first.admin_id)
    admin.password = get_password_hash("Other@123")
    await db_session.commit()

    await _seed(db_session, admin_password="NewSeed@123")

    admin = await db_session.get(Admin, first.admin_id)
    assert verify_password("Other@123", admin.password)
    assert not verify_password("NewSeed@123", admin.password)


async def test_lookup_is_by_the_system_flag_not_by_username(db_session):
    first = await _seed(db_session)

    admin = await db_session.get(Admin, first.admin_id)
    admin.username = "renamed-system"
    await db_session.commit()

    report = await _seed(db_session)

    assert report.admin_created is False
    assert report.admin_id == first.admin_id

    count = await db_session.scalar(
        select(func.count()).select_from(Admin).where(Admin.is_system.is_(True))
    )
    assert count == 1

    # No account was created under the configured username.
    duplicate = await db_session.scalar(
        select(Admin).where(Admin.username == "admin")
    )
    assert duplicate is None


async def test_an_existing_username_is_adopted_without_touching_its_password(
    db_session,
):
    """A dev database may already hold an account named ``admin``."""
    existing = Admin(
        name="Old Admin",
        username="admin",
        email="old@example.com",
        password=get_password_hash("Old@123"),
        is_headquarter=True,
        is_active=True,
    )
    db_session.add(existing)
    await db_session.commit()

    report = await _seed(db_session)

    assert report.admin_created is False
    assert report.admin_id == existing.id

    adopted = await db_session.get(Admin, existing.id)
    assert adopted.is_system is True
    assert adopted.is_protected is True
    assert adopted.email == "old@example.com"
    assert verify_password("Old@123", adopted.password)


async def test_display_names_are_refreshed_on_every_run(db_session):
    await _seed(db_session)

    await db_session.execute(
        update(Permission)
        .where(Permission.backend_code == "ai_server_update")
        .values(display_name="Ai Server Update")
    )
    await db_session.commit()

    report = await _seed(db_session)
    assert report.refreshed_permissions == 1

    row = await db_session.scalar(
        select(Permission).where(
            Permission.backend_code == "ai_server_update"
        )
    )
    assert row.display_name == "AI Server Update"

    api_key_role = await db_session.scalar(
        select(Permission).where(
            Permission.backend_code == "api_key_role_assign"
        )
    )
    assert api_key_role.display_name == "API Key Role Assign"


async def test_the_seed_report_is_human_readable(db_session):
    report = await _seed(db_session)
    text = format_seed_report(report)

    assert "permission" in text
    assert f"id={report.admin_id}" in text
