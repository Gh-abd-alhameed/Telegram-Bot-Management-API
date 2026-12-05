"""Sync the permission codes with the database.

`core/permissions.py` is the source of truth for the codes every route
requires, but a code that is absent from the `permissions` table makes the
route answer 403. This script closes that gap and is safe to run repeatedly:

* missing codes are inserted;
* the ``group_name`` and ``display_name`` of existing rows are refreshed
  from the catalog, so a rename reaches the database on the next run.

Usage (from the project root)::

    python -m scripts.seed_permissions            # insert missing + refresh names
    python -m scripts.seed_permissions --dry-run  # report without writing
    python -m scripts.seed_permissions --check    # exit 1 if codes are missing

`--check` is meant for a deployment gate: it changes nothing and fails the
command when the database has drifted from the catalog.
"""

import argparse
import asyncio
from pathlib import Path

from dotenv import load_dotenv

# `db.postgres` reads DATABASE_URL at import time, so the environment file
# has to be loaded before the project modules are imported. The tests set
# DATABASE_URL themselves and `load_dotenv` does not override an existing
# variable, so importing this module from the suite is safe.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from sqlalchemy import select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from core.permissions import ALL_PERMISSION_CODES  # noqa: E402
from db.postgres import AsyncSessionLocal, engine  # noqa: E402
from models.reference import Permission  # noqa: E402
from services.initial_data import upsert_permissions  # noqa: E402


async def missing_permission_codes(session: AsyncSession) -> list[str]:
    """Return the catalog codes that have no row in the database."""
    existing = set(
        (await session.scalars(select(Permission.backend_code))).all()
    )
    return [code for code in ALL_PERMISSION_CODES if code not in existing]


async def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="report the missing codes without writing anything.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="write nothing and exit with status 1 when codes are missing.",
    )
    args = parser.parse_args(argv)

    try:
        async with AsyncSessionLocal() as session:
            missing = await missing_permission_codes(session)

            if args.check:
                if missing:
                    print(
                        f"missing {len(missing)} permission code(s): "
                        + ", ".join(missing)
                    )
                    return 1
                print(
                    f"all {len(ALL_PERMISSION_CODES)} permission codes are present."
                )
                return 0

            if args.dry_run:
                if missing:
                    print(
                        f"would insert {len(missing)} permission code(s): "
                        + ", ".join(missing)
                    )
                else:
                    print("nothing to insert - the catalog is already complete.")
                return 0

            inserted, refreshed = await upsert_permissions(session)
            await session.commit()

            if inserted:
                print(
                    f"inserted {len(inserted)} permission code(s): "
                    + ", ".join(inserted)
                )
            else:
                print("nothing to insert - the catalog is already complete.")
            if refreshed:
                print(f"refreshed {refreshed} existing display name(s).")
            return 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
