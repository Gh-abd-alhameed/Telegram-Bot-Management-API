"""Idempotent startup seed: permissions, the SUPER_ADMIN role and the
system administrator account.

The seed runs on every server start (see ``main.lifespan``) and can also be
triggered manually through ``python -m scripts.bootstrap_admin`` or
``python -m scripts.seed_permissions``. It is safe to run repeatedly:

* every permission code missing from ``core.permissions`` is inserted, and
  the display names of existing rows are refreshed from the catalog so
  code and database cannot drift apart;
* the ``SUPER_ADMIN`` role is created if needed (``is_system=True``),
  marked as a system row either way, and receives every permission;
* exactly one administrator row with ``is_system=True`` is ensured. The
  lookup is by the flag, not by username, so a renamed system account is
  never duplicated. A freshly created system account gets the configured
  credentials (``core.config`` SEED_* variables); an existing one keeps
  its password and profile untouched.

Concurrency is handled with a PostgreSQL transaction-level advisory lock
(``pg_advisory_xact_lock``), so two instances starting at the same time
serialise instead of racing. The caller owns the transaction: the helper
flushes but never commits.
"""

from dataclasses import dataclass

from sqlalchemy import insert, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.enums import RoleAppliesTo
from core.permissions import ALL_PERMISSION_CODES, build_permission
from helper.utils import get_password_hash
from models.reference import Admin, Permission, Role, admin_roles, role_permissions

# Fixed key for pg_advisory_xact_lock. Any stable nonzero bigint works;
# a project-specific value avoids clashing with other locks.
ADVISORY_LOCK_KEY = 0x5EED_0001

SUPER_ADMIN_KEY = "SUPER_ADMIN"
SUPER_ADMIN_NAME = "Super Admin"


@dataclass
class SeedReport:
    """What one seed run actually did - used for logging and tests."""

    inserted_permissions: list[str]
    refreshed_permissions: int
    role_created: bool
    permissions_linked: int
    admin_created: bool
    admin_id: int


async def take_seed_lock(session: AsyncSession) -> None:
    """Serialise concurrent seed runs for the duration of the transaction."""
    await session.execute(
        text("SELECT pg_advisory_xact_lock(:key)"), {"key": ADVISORY_LOCK_KEY}
    )


async def upsert_permissions(session: AsyncSession) -> tuple[list[str], int]:
    """Insert missing permission codes and refresh the existing display names.

    Returns ``(inserted_codes, refreshed_row_count)``. The caller owns the
    transaction.
    """
    existing_rows = (
        await session.execute(select(Permission.backend_code, Permission))
    ).all()
    existing = {code: row for code, row in existing_rows}

    missing = [code for code in ALL_PERMISSION_CODES if code not in existing]
    if missing:
        await session.execute(
            insert(Permission), [build_permission(code) for code in missing]
        )

    # The display names live in code; keep the database in sync on every
    # run so a catalogue fix reaches every deployment automatically.
    refreshed = 0
    for code, row in existing.items():
        values = build_permission(code)
        if (
            row.display_name != values["display_name"]
            or row.group_name != values["group_name"]
        ):
            row.display_name = values["display_name"]
            row.group_name = values["group_name"]
            refreshed += 1

    await session.flush()
    return missing, refreshed


async def _ensure_super_admin_role(
    session: AsyncSession,
) -> tuple[Role, bool, int]:
    """Create or normalise the SUPER_ADMIN role and link every permission."""
    role = await session.scalar(select(Role).where(Role.role_key == SUPER_ADMIN_KEY))
    created = False
    if role is None:
        role = Role(
            role_key=SUPER_ADMIN_KEY,
            role_name=SUPER_ADMIN_NAME,
            applies_to=RoleAppliesTo.ADMIN.value,
            is_system=True,
            is_protected=True,
        )
        session.add(role)
        await session.flush()
        created = True
    else:
        # The seed owns this row: a manual change to its system flags or
        # scope is corrected on the next startup.
        role.applies_to = RoleAppliesTo.ADMIN.value
        role.is_system = True
        role.is_protected = True

    permission_ids = (await session.scalars(select(Permission.id))).all()
    linked = 0
    if permission_ids:
        result = await session.execute(
            pg_insert(role_permissions)
            .values(
                [
                    {"role_id": role.id, "permission_id": permission_id}
                    for permission_id in permission_ids
                ]
            )
            .on_conflict_do_nothing()
        )
        linked = result.rowcount or 0
    return role, created, linked


async def _ensure_system_admin(
    session: AsyncSession,
    *,
    username: str,
    email: str,
    password: str,
    name: str,
    super_admin: Role,
) -> tuple[Admin, bool]:
    """Ensure exactly one ``is_system`` administrator account exists.

    The lookup is by the ``is_system`` flag, not by username: a renamed
    system account must never cause a duplicate. An existing non-system
    account that happens to use the configured username is adopted and
    marked as the system account (its password stays untouched); otherwise
    the account is created with the configured credentials.
    """
    admin = await session.scalar(select(Admin).where(Admin.is_system.is_(True)))
    created = False
    if admin is None:
        admin = await session.scalar(
            select(Admin).where(Admin.username == username)
        )
        if admin is not None:
            # Adopt the existing account instead of failing the unique
            # username constraint. It keeps its password and profile.
            admin.is_system = True
            admin.is_protected = True
        else:
            admin = Admin(
                name=name,
                username=username,
                email=email,
                password=get_password_hash(password),
                department_id=None,
                scope_id=None,
                is_headquarter=True,
                is_active=True,
                is_system=True,
                is_protected=True,
            )
            session.add(admin)
            await session.flush()
            created = True

    await session.execute(
        pg_insert(admin_roles)
        .values(admin_id=admin.id, role_id=super_admin.id)
        .on_conflict_do_nothing()
    )
    return admin, created


async def seed_initial_data(
    session: AsyncSession,
    *,
    admin_username: str | None = None,
    admin_email: str | None = None,
    admin_password: str | None = None,
    admin_name: str | None = None,
) -> SeedReport:
    """Seed the permission catalog, SUPER_ADMIN and the system account.

    Takes the advisory lock first, then performs every step in the
    caller's transaction. Flushes but never commits. The credential
    arguments override ``core.config`` (used by ``bootstrap_admin``);
    they only apply when a system account has to be created from scratch.
    """
    await take_seed_lock(session)

    inserted_permissions, refreshed = await upsert_permissions(session)
    super_admin, role_created, linked = await _ensure_super_admin_role(session)
    admin, admin_created = await _ensure_system_admin(
        session,
        username=admin_username or settings.SEED_ADMIN_USERNAME,
        email=admin_email or settings.SEED_ADMIN_EMAIL,
        password=admin_password or settings.SEED_ADMIN_PASSWORD,
        name=admin_name or settings.SEED_ADMIN_NAME,
        super_admin=super_admin,
    )
    await session.flush()

    return SeedReport(
        inserted_permissions=inserted_permissions,
        refreshed_permissions=refreshed,
        role_created=role_created,
        permissions_linked=linked,
        admin_created=admin_created,
        admin_id=admin.id,
    )


def format_seed_report(report: SeedReport) -> str:
    """One human-readable line summarising a seed run."""
    return (
        f"seed: inserted {len(report.inserted_permissions)} permission code(s), "
        f"refreshed {report.refreshed_permissions} display name(s), "
        f"SUPER_ADMIN role {'created' if report.role_created else 'ensured'}, "
        f"linked {report.permissions_linked} new permission(s), "
        f"system admin {'created' if report.admin_created else 'ensured'} "
        f"(id={report.admin_id})."
    )
