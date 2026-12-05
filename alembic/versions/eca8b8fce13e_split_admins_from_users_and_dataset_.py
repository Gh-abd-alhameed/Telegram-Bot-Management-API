"""split admins from users and dataset owners

The dashboard and the end-user panel get separate account tables:

* ``admins``      - dashboard accounts (and ``admin_roles`` for their roles).
* ``users``       - end-user accounts (``user_roles`` already existed).

Both tables share ``permissions``, ``roles`` and ``role_permissions``.
``roles.applies_to`` records whether a role may be assigned to an admin, a
user or both.

The existing ``users`` table contains both kinds of account because it was
originally created as ``admins`` and later renamed. This revision copies the
``role_layer = 'admin'`` rows into ``admins`` (keeping their ids), moves their
role assignments to ``admin_roles`` and then removes them from ``users``.

Training datasets and Telegram bots get an explicit ``admin_id`` so a record
can record which side of the split created it:

* ``ai_training_datasets``: exactly one of ``user_id`` / ``admin_id`` is set.
* ``telegram_bots``: user bots keep ``user_id``; system bots use ``admin_id``.

Admin-owned API keys are deleted: the admin panel is JWT-only. The downgrade
cannot restore them.

Revision ID: eca8b8fce13e
Revises: b7e2c4f81a93
Create Date: 2026-10-21 22:47:16.072644

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'eca8b8fce13e'
down_revision: Union[str, Sequence[str], None] = 'b7e2c4f81a93'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # --- 1. the admin account table --------------------------------------
    op.create_table(
        'admins',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=150), nullable=False),
        sa.Column('username', sa.String(length=150), nullable=False),
        sa.Column('email', sa.String(length=150), nullable=False),
        sa.Column('password', sa.Text(), nullable=False),
        sa.Column('department_id', sa.BigInteger(), nullable=True),
        sa.Column('scope_id', sa.BigInteger(), nullable=True),
        sa.Column(
            'is_headquarter',
            sa.Boolean(),
            server_default=sa.text('false'),
            nullable=False,
        ),
        sa.Column(
            'is_active',
            sa.Boolean(),
            server_default=sa.text('false'),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ['department_id'],
            ['departments.id'],
            ondelete='RESTRICT',
        ),
        sa.ForeignKeyConstraint(
            ['scope_id'],
            ['scopes.id'],
            ondelete='RESTRICT',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_admins_email'), 'admins', ['email'], unique=True)
    op.create_index(
        op.f('ix_admins_username'), 'admins', ['username'], unique=True
    )

    # --- 2. admin role assignments ---------------------------------------
    op.create_table(
        'admin_roles',
        sa.Column('admin_id', sa.BigInteger(), nullable=False),
        sa.Column('role_id', sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ['admin_id'], ['admins.id'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['role_id'], ['roles.id'], ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('admin_id', 'role_id'),
    )

    # --- 3. which side a role belongs to ---------------------------------
    op.add_column(
        'roles',
        sa.Column(
            'applies_to',
            sa.String(length=20),
            server_default='both',
            nullable=False,
        ),
    )

    # --- 4. dataset owner columns ----------------------------------------
    # user_id becomes nullable before the admin-owned rows are moved, and
    # the FK on admin_id exists before the backfill so the ids are checked.
    op.add_column(
        'ai_training_datasets',
        sa.Column('admin_id', sa.BigInteger(), nullable=True),
    )
    op.alter_column(
        'ai_training_datasets',
        'user_id',
        existing_type=sa.BigInteger(),
        nullable=True,
    )
    op.create_foreign_key(
        'ai_training_datasets_admin_id_fkey',
        'ai_training_datasets',
        'admins',
        ['admin_id'],
        ['id'],
        ondelete='RESTRICT',
    )

    # --- 5. Telegram bot creator -----------------------------------------
    op.add_column(
        'telegram_bots',
        sa.Column('admin_id', sa.BigInteger(), nullable=True),
    )
    op.create_foreign_key(
        'telegram_bots_admin_id_fkey',
        'telegram_bots',
        'admins',
        ['admin_id'],
        ['id'],
        ondelete='RESTRICT',
    )
    op.create_index(
        op.f('ix_telegram_bots_admin_id'),
        'telegram_bots',
        ['admin_id'],
        unique=False,
    )

    # --- 6. move the admin accounts --------------------------------------
    # Ids are preserved so datasets, bots and role rows keep pointing at the
    # same principal. The two tables were split from one table, so the ids
    # are unique across both sides at this point.
    op.execute(
        sa.text(
            """
            INSERT INTO admins (
                id, name, username, email, password,
                department_id, scope_id, is_headquarter, is_active
            )
            SELECT
                id, name, username, email, password,
                department_id, scope_id, is_headquarter, is_active
            FROM users
            WHERE role_layer = 'admin'
            """
        )
    )

    op.execute(
        sa.text(
            """
            INSERT INTO admin_roles (admin_id, role_id)
            SELECT ur.user_id, ur.role_id
            FROM user_roles ur
            JOIN users u ON u.id = ur.user_id
            WHERE u.role_layer = 'admin'
            ON CONFLICT DO NOTHING
            """
        )
    )

    # Explicit ids do not advance the sequence, so advance it by hand.
    op.execute(
        sa.text(
            """
            SELECT setval(
                pg_get_serial_sequence('admins', 'id'),
                COALESCE((SELECT MAX(id) FROM admins), 0) + 1,
                false
            )
            """
        )
    )

    # --- 7. move the records owned by admins -----------------------------
    op.execute(
        sa.text(
            """
            UPDATE ai_training_datasets d
            SET admin_id = d.user_id, user_id = NULL
            FROM users u
            WHERE u.id = d.user_id AND u.role_layer = 'admin'
            """
        )
    )

    # System bots created before the split were registered by an admin (the
    # old code stored the admin in user_id). A system bot whose creator is
    # unknown keeps user_id = NULL and admin_id = NULL.
    op.execute(
        sa.text(
            """
            UPDATE telegram_bots b
            SET admin_id = CASE
                    WHEN u.role_layer = 'admin' THEN b.user_id
                    ELSE NULL
                END,
                user_id = NULL
            FROM users u
            WHERE u.id = b.user_id AND b.bot_type = 'system'
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE telegram_bots
            SET user_id = NULL
            WHERE bot_type = 'system' AND user_id IS NOT NULL
            """
        )
    )

    # --- 8. remove the admin rows from users -----------------------------
    # The dashboard is JWT-only; admin API keys are not carried over.
    op.execute(
        sa.text(
            """
            DELETE FROM api_keys
            WHERE user_id IN (
                SELECT id FROM users WHERE role_layer = 'admin'
            )
            """
        )
    )
    # user_roles rows cascade; datasets and bots no longer point at these ids.
    op.execute(sa.text("DELETE FROM users WHERE role_layer = 'admin'"))
    op.drop_column('users', 'role_layer')

    # --- 9. dataset constraints and Chroma column ------------------------
    op.drop_column('ai_training_datasets', 'chroma_vector_id')
    op.create_check_constraint(
        'ck_ai_training_datasets_exactly_one_owner',
        'ai_training_datasets',
        '(user_id IS NULL) <> (admin_id IS NULL)',
    )

    # --- 10. Telegram bot owner constraint -------------------------------
    op.create_check_constraint(
        'ck_telegram_bots_owner_matches_type',
        'telegram_bots',
        "(bot_type = 'system' AND user_id IS NULL) OR "
        "(bot_type = 'user' AND user_id IS NOT NULL AND admin_id IS NULL)",
    )

    # --- 11. infer which roles each side already used --------------------
    op.execute(
        sa.text(
            """
            UPDATE roles r
            SET applies_to = 'admin'
            WHERE EXISTS (
                    SELECT 1 FROM admin_roles ar WHERE ar.role_id = r.id
                )
              AND NOT EXISTS (
                    SELECT 1 FROM user_roles ur WHERE ur.role_id = r.id
                )
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE roles r
            SET applies_to = 'user'
            WHERE EXISTS (
                    SELECT 1 FROM user_roles ur WHERE ur.role_id = r.id
                )
              AND NOT EXISTS (
                    SELECT 1 FROM admin_roles ar WHERE ar.role_id = r.id
                )
            """
        )
    )


def downgrade() -> None:
    """Downgrade schema.

    Admin API keys were deleted by the upgrade and cannot be restored.
    """
    # --- 1. put the layer column back ------------------------------------
    op.add_column(
        'users',
        sa.Column(
            'role_layer',
            sa.String(length=50),
            server_default='user',
            nullable=False,
        ),
    )

    # Refuse to merge when an admin now reuses a user's login identifier:
    # silently renaming or dropping an account would be worse than a clear
    # failure that lets an operator resolve the conflict first.
    duplicates = op.get_bind().scalar(
        sa.text(
            """
            SELECT count(*)
            FROM admins a
            JOIN users u
              ON u.username = a.username OR u.email = a.email
            """
        )
    )
    if duplicates:
        raise RuntimeError(
            "Cannot downgrade: an admin username or email now collides "
            "with a user account. Resolve the conflict first."
        )

    # --- 2. map admin ids to user ids ------------------------------------
    # Ids stay the same unless a user created after the split took that id.
    op.execute(
        sa.text(
            """
            CREATE TEMP TABLE _admin_id_map (
                old_id bigint PRIMARY KEY,
                new_id bigint NOT NULL
            )
            """
        )
    )
    op.execute(
        sa.text(
            """
            INSERT INTO _admin_id_map (old_id, new_id)
            SELECT a.id, a.id
            FROM admins a
            WHERE NOT EXISTS (SELECT 1 FROM users u WHERE u.id = a.id)
            """
        )
    )
    op.execute(
        sa.text(
            """
            INSERT INTO _admin_id_map (old_id, new_id)
            SELECT a.id, nextval('users_id_seq')
            FROM admins a
            WHERE EXISTS (SELECT 1 FROM users u WHERE u.id = a.id)
            """
        )
    )

    # --- 3. merge admins back into users ---------------------------------
    op.execute(
        sa.text(
            """
            INSERT INTO users (
                id, name, username, email, password,
                department_id, scope_id, is_headquarter, is_active,
                role_layer
            )
            SELECT
                m.new_id, a.name, a.username, a.email, a.password,
                a.department_id, a.scope_id, a.is_headquarter, a.is_active,
                'admin'
            FROM admins a
            JOIN _admin_id_map m ON m.old_id = a.id
            """
        )
    )

    # --- 4. move admin-owned records back to user_id ---------------------
    op.execute(
        sa.text(
            """
            UPDATE ai_training_datasets d
            SET user_id = m.new_id, admin_id = NULL
            FROM _admin_id_map m
            WHERE d.admin_id = m.old_id
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE telegram_bots b
            SET user_id = m.new_id, admin_id = NULL
            FROM _admin_id_map m
            WHERE b.admin_id = m.old_id
            """
        )
    )
    op.execute(
        sa.text(
            """
            INSERT INTO user_roles (user_id, role_id)
            SELECT m.new_id, ar.role_id
            FROM admin_roles ar
            JOIN _admin_id_map m ON m.old_id = ar.admin_id
            ON CONFLICT DO NOTHING
            """
        )
    )

    # --- 5. dataset schema back to its previous shape --------------------
    op.drop_constraint(
        'ck_ai_training_datasets_exactly_one_owner',
        'ai_training_datasets',
        type_='check',
    )
    op.drop_constraint(
        'ai_training_datasets_admin_id_fkey',
        'ai_training_datasets',
        type_='foreignkey',
    )
    op.drop_column('ai_training_datasets', 'admin_id')
    op.alter_column(
        'ai_training_datasets',
        'user_id',
        existing_type=sa.BigInteger(),
        nullable=False,
    )
    op.add_column(
        'ai_training_datasets',
        sa.Column('chroma_vector_id', sa.Text(), nullable=True),
    )

    # --- 6. Telegram bot schema back to its previous shape ---------------
    op.drop_constraint(
        'ck_telegram_bots_owner_matches_type',
        'telegram_bots',
        type_='check',
    )
    op.drop_index(
        op.f('ix_telegram_bots_admin_id'), table_name='telegram_bots'
    )
    op.drop_constraint(
        'telegram_bots_admin_id_fkey',
        'telegram_bots',
        type_='foreignkey',
    )
    op.drop_column('telegram_bots', 'admin_id')

    # --- 7. drop the admin tables ----------------------------------------
    op.drop_table('admin_roles')
    op.drop_index(op.f('ix_admins_username'), table_name='admins')
    op.drop_index(op.f('ix_admins_email'), table_name='admins')
    op.drop_table('admins')
    op.drop_column('roles', 'applies_to')

    # --- 8. keep the users sequence ahead of the merged ids --------------
    op.execute(
        sa.text(
            """
            SELECT setval(
                'users_id_seq',
                COALESCE((SELECT MAX(id) FROM users), 0) + 1,
                false
            )
            """
        )
    )
    op.execute(sa.text("DROP TABLE _admin_id_map"))
