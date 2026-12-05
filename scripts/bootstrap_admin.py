"""Create the first dashboard administrator.

The startup seed (``services.initial_data.seed_initial_data``) already does
this on every server start, so this script exists for operators who want
to prepare the database explicitly - for example right after
``alembic upgrade head`` on a fresh machine::

    python -m scripts.bootstrap_admin --username admin --email admin@example.com --password 'Admin@123'

The credentials can also come from the environment, which keeps the password
out of the shell history::

    SEED_ADMIN_USERNAME=admin
    SEED_ADMIN_EMAIL=admin@example.com
    SEED_ADMIN_PASSWORD=Admin@123
    SEED_ADMIN_NAME="Administrator"

Everything is idempotent:

* every permission code from ``core.permissions`` is inserted and existing
  display names are refreshed;
* the ``SUPER_ADMIN`` role is created if needed (as a frozen system row)
  and receives every permission;
* exactly one ``is_system`` administrator account is ensured. A new account
  gets the configured credentials; an existing system account keeps its
  password and profile untouched.
"""

import argparse
import asyncio
import os
import re
from pathlib import Path

from dotenv import load_dotenv

# `db.postgres` reads DATABASE_URL at import time.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from db.postgres import AsyncSessionLocal, engine  # noqa: E402
from services.initial_data import (  # noqa: E402
    format_seed_report,
    seed_initial_data,
)


USERNAME_PATTERN = r"^(?!.*\.\.)(?!.*_)(?!^\.)(?!.*\.$)[a-z0-9._]+$"
EMAIL_PATTERN = (
    r"^(?!\.)[a-zA-Z0-9._%+-]+(?<!\.)@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
)
PASSWORD_PATTERN = (
    r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])"
    r"[A-Za-z\d@$!%*?&]{8,}$"
)


def _validate(username: str, email: str, password: str) -> None:
    if not re.match(USERNAME_PATTERN, username):
        raise SystemExit("Invalid username. Use lowercase letters, digits, '.'.")
    if not re.match(EMAIL_PATTERN, email):
        raise SystemExit("Invalid email address.")
    if not re.match(PASSWORD_PATTERN, password):
        raise SystemExit(
            "Invalid password. It needs at least 8 characters, one uppercase, "
            "one lowercase, one digit and one special character (@$!%*?&)."
        )


async def bootstrap(
    session: AsyncSession,
    *,
    username: str,
    email: str,
    password: str,
    name: str,
):
    """Run the idempotent startup seed with explicit admin credentials.

    Delegates to :func:`services.initial_data.seed_initial_data`, which
    owns the advisory lock, the permission upsert, the SUPER_ADMIN role
    and the system account. The caller owns the transaction.
    """
    return await seed_initial_data(
        session,
        admin_username=username,
        admin_email=email,
        admin_password=password,
        admin_name=name,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ensure the permission catalog, SUPER_ADMIN and the system admin.",
    )
    parser.add_argument(
        "--username",
        default=os.getenv("SEED_ADMIN_USERNAME"),
        help="Admin username (or SEED_ADMIN_USERNAME).",
    )
    parser.add_argument(
        "--email",
        default=os.getenv("SEED_ADMIN_EMAIL"),
        help="Admin email (or SEED_ADMIN_EMAIL).",
    )
    parser.add_argument(
        "--password",
        default=os.getenv("SEED_ADMIN_PASSWORD"),
        help="Admin password (or SEED_ADMIN_PASSWORD).",
    )
    parser.add_argument(
        "--name",
        default=os.getenv("SEED_ADMIN_NAME", "Administrator"),
        help="Display name (or SEED_ADMIN_NAME).",
    )
    args = parser.parse_args(argv)

    missing = [
        option
        for option, value in (
            ("--username", args.username),
            ("--email", args.email),
            ("--password", args.password),
        )
        if not value
    ]
    if missing:
        parser.error(
            "missing credentials: "
            + ", ".join(missing)
            + " (or set the matching SEED_ADMIN_* variables)"
        )

    username = args.username.strip().lower()
    email = args.email.strip().lower()
    _validate(username, email, args.password)

    async def run() -> int:
        try:
            async with AsyncSessionLocal() as session:
                report = await bootstrap(
                    session,
                    username=username,
                    email=email,
                    password=args.password,
                    name=args.name.strip(),
                )
                await session.commit()
        finally:
            await engine.dispose()

        print(format_seed_report(report))
        print(
            f"system admin id={report.admin_id}; an existing account's "
            f"password and profile were left unchanged."
        )
        return 0

    return asyncio.run(run())


if __name__ == "__main__":
    raise SystemExit(main())
