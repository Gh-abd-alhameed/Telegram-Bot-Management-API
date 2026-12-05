"""add the sessions table

A signed JWT cannot be withdrawn, so a session row holds the stateful half of
the authentication: the digest of the refresh token, the moment the session
expires and the moment it was revoked.

The owner of a session is either a dashboard account or an end user. The two
live in different tables with independent id sequences, so the owner is
recorded the same way the dataset owner is: one foreign key plus a check
that exactly one of them is set.

Revision ID: d7e2a9c41b83
Revises: c4f1b8a2d7e9
Create Date: 2026-10-22 11:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd7e2a9c41b83'
down_revision: Union[str, Sequence[str], None] = 'c4f1b8a2d7e9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'sessions',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('admin_id', sa.BigInteger(), nullable=True),
        sa.Column('user_id', sa.BigInteger(), nullable=True),
        sa.Column('refresh_token_hash', sa.String(length=255), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.CheckConstraint(
            '(admin_id IS NOT NULL AND user_id IS NULL) OR '
            '(admin_id IS NULL AND user_id IS NOT NULL)',
            name='ck_sessions_exactly_one_owner',
        ),
        sa.ForeignKeyConstraint(
            ['admin_id'], ['admins.id'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['user_id'], ['users.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_sessions_admin_id'), 'sessions', ['admin_id'], unique=False
    )
    op.create_index(
        op.f('ix_sessions_user_id'), 'sessions', ['user_id'], unique=False
    )
    op.create_index(
        op.f('ix_sessions_refresh_token_hash'),
        'sessions',
        ['refresh_token_hash'],
        unique=True,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_sessions_refresh_token_hash'), table_name='sessions')
    op.drop_index(op.f('ix_sessions_user_id'), table_name='sessions')
    op.drop_index(op.f('ix_sessions_admin_id'), table_name='sessions')
    op.drop_table('sessions')
