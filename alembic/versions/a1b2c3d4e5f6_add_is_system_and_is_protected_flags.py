"""add is_system and is_protected flags, retire the permission write codes

Revision ID: a1b2c3d4e5f6
Revises: cbc5c80f262c
Create Date: 2026-10-24

Two additive boolean columns are introduced:

* ``is_system`` on ``admins``, ``roles`` and ``api_key_roles`` - rows
  created by the seed only. Through the API they are frozen: no update,
  no delete, no permission link/unlink, from any account (the system
  account itself included, except for its own name/email/password).
* ``is_protected`` on every table an administrator can interact with -
  once true, the row can only be modified or deleted by a system
  account.

Both default to ``false`` so existing rows keep their behaviour.

The permission catalog becomes read-only, so the two codes that existed
only to drive the (now removed) create/delete endpoints are retired
from the database. The foreign keys on ``role_permissions`` and
``api_key_role_permissions`` cascade, so their links disappear with the
rows. The catalog in ``core/permissions.py`` drops the same codes, and
if they are ever needed again they can simply be re-added there - the
startup seed will insert them again.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = 'cbc5c80f262c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_PROTECTED_ONLY_TABLES = (
    "users",
    "scopes",
    "departments",
    "categories",
    "api_keys",
    "ai_training_datasets",
    "ai_servers",
    "ai_models",
    "telegram_bots",
    "telegram_chats",
)

_SYSTEM_AND_PROTECTED_TABLES = (
    "admins",
    "roles",
    "api_key_roles",
)

_RETIRED_PERMISSION_CODES = ("permission_create", "permission_delete")


def upgrade() -> None:
    """Upgrade schema."""
    for table in _PROTECTED_ONLY_TABLES:
        op.add_column(
            table,
            sa.Column(
                "is_protected",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("false"),
            ),
        )

    for table in _SYSTEM_AND_PROTECTED_TABLES:
        op.add_column(
            table,
            sa.Column(
                "is_system",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("false"),
            ),
        )
        op.add_column(
            table,
            sa.Column(
                "is_protected",
                sa.Boolean(),
                nullable=False,
                server_default=sa.text("false"),
            ),
        )

    # Retire the codes that backed the removed permission write endpoints.
    bind = op.get_bind()
    for code in _RETIRED_PERMISSION_CODES:
        bind.execute(
            sa.text("DELETE FROM permissions WHERE backend_code = :code"),
            {"code": code},
        )


def downgrade() -> None:
    """Downgrade schema."""
    bind = op.get_bind()
    for code in _RETIRED_PERMISSION_CODES:
        bind.execute(
            sa.text(
                "INSERT INTO permissions (group_name, display_name, backend_code) "
                "VALUES (:group_name, :display_name, :backend_code) "
                "ON CONFLICT (backend_code) DO NOTHING"
            ),
            {
                "group_name": "permission",
                "display_name": code.replace("_", " ").title(),
                "backend_code": code,
            },
        )

    for table in _SYSTEM_AND_PROTECTED_TABLES:
        op.drop_column(table, "is_protected")
        op.drop_column(table, "is_system")

    for table in _PROTECTED_ONLY_TABLES:
        op.drop_column(table, "is_protected")
