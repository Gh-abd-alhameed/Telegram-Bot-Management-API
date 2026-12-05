"""replace the PostgreSQL enum columns with plain text columns

The two enumerated columns (`users.role_layer` and `telegram_bots.bot_type`)
are stored as text instead of a PostgreSQL ENUM type. The allowed values are
defined once in `core/enums.py` and are validated by the API layer, which
answers 422 for an unknown value. A portable VARCHAR column keeps the
schema easy to extend and removes the enum type lifecycle from the
migrations.

Revision ID: b7e2c4f81a93
Revises: 84176c6a984c
Create Date: 2026-10-20 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'b7e2c4f81a93'
down_revision: Union[str, Sequence[str], None] = '84176c6a984c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


userrolelayer_enum = postgresql.ENUM('admin', 'user', name='userrolelayer')
telegrambottype_enum = postgresql.ENUM('system', 'user', name='telegrambottype')


def upgrade() -> None:
    """Store the enumerated columns as plain text."""
    # The current default is an expression on the enum type
    # ('user'::userrolelayer), so it is dropped first: it would otherwise
    # block both the type change and the removal of the type itself.
    op.alter_column('users', 'role_layer', server_default=None)
    op.alter_column(
        'users',
        'role_layer',
        existing_type=userrolelayer_enum,
        type_=sa.String(50),
        existing_server_default=None,
        postgresql_using='role_layer::text',
    )
    op.alter_column('users', 'role_layer', server_default=sa.text("'user'"))

    op.alter_column('telegram_bots', 'bot_type', server_default=None)
    op.alter_column(
        'telegram_bots',
        'bot_type',
        existing_type=telegrambottype_enum,
        type_=sa.String(50),
        existing_server_default=None,
        postgresql_using='bot_type::text',
    )
    op.alter_column('telegram_bots', 'bot_type', server_default=sa.text("'system'"))

    # The types are no longer referenced by any column.
    userrolelayer_enum.drop(op.get_bind(), checkfirst=True)
    telegrambottype_enum.drop(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    """Restore the PostgreSQL enum columns."""
    userrolelayer_enum.create(op.get_bind(), checkfirst=True)
    op.alter_column('users', 'role_layer', server_default=None)
    op.alter_column(
        'users',
        'role_layer',
        existing_type=sa.String(50),
        type_=userrolelayer_enum,
        existing_server_default=None,
        postgresql_using='role_layer::userrolelayer',
    )
    op.alter_column('users', 'role_layer', server_default=sa.text("'user'"))

    telegrambottype_enum.create(op.get_bind(), checkfirst=True)
    op.alter_column('telegram_bots', 'bot_type', server_default=None)
    op.alter_column(
        'telegram_bots',
        'bot_type',
        existing_type=sa.String(50),
        type_=telegrambottype_enum,
        existing_server_default=None,
        postgresql_using='bot_type::telegrambottype',
    )
    op.alter_column('telegram_bots', 'bot_type', server_default=sa.text("'system'"))
