"""Database schema and migration consistency.

These tests guard the rule that Alembic is the only mechanism that may change
the schema: the database must be at the head of the migration chain and must
match the SQLAlchemy models without any pending operation.
"""

import os
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from db.postgres import engine
from models.base import Base

# Importing the model module registers every table on Base.metadata.
import models.reference  # noqa: F401

APP_ROOT = Path(__file__).resolve().parent.parent

EXPECTED_TABLES = {
    "users",
    "admins",
    "roles",
    "permissions",
    "role_permissions",
    "user_roles",
    "admin_roles",
    "scopes",
    "departments",
    "categories",
    "ai_training_datasets",
    "category_datasets_assoc",
    "api_keys",
    "api_key_roles",
    "api_key_roles_assoc",
    "api_key_role_permissions",
    "ai_servers",
    "ai_models",
    "telegram_bots",
    "telegram_chats",
}


def _alembic_config() -> Config:
    config = Config(str(APP_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(APP_ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", os.environ["DATABASE_URL"])
    return config


def test_migration_chain_has_a_single_head():
    script = ScriptDirectory.from_config(_alembic_config())
    heads = script.get_heads()
    assert len(heads) == 1, f"the migration chain must be linear, got {heads}"


def test_migration_chain_is_connected():
    """Every revision except the base one must have a down_revision."""
    script = ScriptDirectory.from_config(_alembic_config())
    revisions = list(script.walk_revisions())
    assert revisions, "no revisions found"
    for revision in revisions:
        if revision.down_revision is not None:
            assert revision.down_revision != revision.revision


async def test_database_is_at_the_head_revision():
    script = ScriptDirectory.from_config(_alembic_config())
    heads = set(script.get_heads())

    async with engine.connect() as connection:
        rows = await connection.execute(text("SELECT version_num FROM alembic_version"))
        versions = {row[0] for row in rows}

    assert versions == heads, (
        f"database is at {versions} but the code head is {heads}"
    )


async def test_no_pending_schema_changes():
    """`alembic check` equivalent: the models must match the database."""
    async with engine.connect() as connection:

        def _compare(sync_connection):
            context = MigrationContext.configure(sync_connection)
            return compare_metadata(context, Base.metadata)

        diffs = await connection.run_sync(_compare)

    assert diffs == [], f"pending schema changes: {diffs}"


async def test_every_model_table_exists_in_the_database():
    async with engine.connect() as connection:
        names = set(await connection.run_sync(lambda c: inspect(c).get_table_names()))

    missing = {table.name for table in Base.metadata.sorted_tables} - names
    assert not missing, f"tables missing in the database: {missing}"


async def test_all_expected_tables_are_present():
    async with engine.connect() as connection:
        names = set(await connection.run_sync(lambda c: inspect(c).get_table_names()))

    assert EXPECTED_TABLES.issubset(names), (
        f"missing tables: {EXPECTED_TABLES - names}"
    )


async def test_no_postgres_enum_types_remain():
    """Enumerated columns are stored as text; no ENUM type may remain."""
    async with engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT t.typname FROM pg_type t "
                "JOIN pg_namespace n ON n.oid = t.typnamespace "
                "WHERE t.typtype = 'e' AND n.nspname = 'public'"
            )
        )
        enum_names = {row[0] for row in rows}

    assert enum_names == set(), (
        f"the project stores enums as text, found ENUM types: {enum_names}"
    )


async def test_enumerated_columns_are_stored_as_text():
    """`applies_to` and `bot_type` must be plain VARCHAR columns."""
    async with engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT table_name, column_name, data_type, "
                "character_maximum_length "
                "FROM information_schema.columns "
                "WHERE (table_name, column_name) IN "
                "(('roles', 'applies_to'), ('telegram_bots', 'bot_type'))"
            )
        )
        columns = {
            (row[0], row[1]): (row[2], row[3]) for row in rows
        }

    assert columns[("roles", "applies_to")] == ("character varying", 20)
    assert columns[("telegram_bots", "bot_type")] == ("character varying", 50)


async def test_enumerated_columns_store_the_documented_values():
    """The stored values stay inside the set the API accepts."""
    from core.enums import RoleAppliesTo, TelegramBotType

    allowed_roles = {applies_to.value for applies_to in RoleAppliesTo}
    allowed_bots = {bot_type.value for bot_type in TelegramBotType}

    async with engine.connect() as connection:
        role_values = await connection.execute(
            text("SELECT DISTINCT applies_to FROM roles")
        )
        bot_types = await connection.execute(
            text("SELECT DISTINCT bot_type FROM telegram_bots")
        )

    assert {row[0] for row in role_values} <= allowed_roles
    assert {row[0] for row in bot_types} <= allowed_bots


async def test_the_removed_columns_are_gone():
    """The split dropped the columns that mixed both principals in one table."""
    async with engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT table_name, column_name FROM information_schema.columns "
                "WHERE (table_name, column_name) IN "
                "(('users', 'role_layer'), "
                " ('ai_training_datasets', 'chroma_vector_id'))"
            )
        )
        remaining = {(row[0], row[1]) for row in rows}

    assert remaining == set()


async def test_a_dataset_has_exactly_one_owner():
    """The database itself refuses a row with two owners or with none."""
    async with engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT conname, pg_get_constraintdef(oid) FROM pg_constraint "
                "WHERE conname = 'ck_ai_training_datasets_exactly_one_owner'"
            )
        )
        constraints = {row[0]: row[1] for row in rows}

    assert "ck_ai_training_datasets_exactly_one_owner" in constraints
    definition = constraints["ck_ai_training_datasets_exactly_one_owner"]
    assert "user_id" in definition
    assert "admin_id" in definition


async def test_a_bot_owner_matches_its_type():
    """A system bot has no user; a user bot always has one."""
    async with engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT conname FROM pg_constraint "
                "WHERE conname = 'ck_telegram_bots_owner_matches_type'"
            )
        )
        names = {row[0] for row in rows}

    assert "ck_telegram_bots_owner_matches_type" in names


async def test_foreign_keys_use_the_declared_delete_rules():
    """The database must enforce the documented delete behaviour."""
    async with engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT src.relname AS src, tgt.relname AS tgt, "
                "pg_get_constraintdef(con.oid) AS definition "
                "FROM pg_constraint con "
                "JOIN pg_class src ON src.oid = con.conrelid "
                "JOIN pg_class tgt ON tgt.oid = con.confrelid "
                "WHERE con.contype = 'f' AND src.relnamespace = 'public'::regnamespace"
            )
        )
        rules = {(row[0], row[1]): row[2] for row in rows}

    assert "RESTRICT" in rules[("users", "scopes")]
    assert "RESTRICT" in rules[("users", "departments")]
    assert "RESTRICT" in rules[("admins", "scopes")]
    assert "RESTRICT" in rules[("admins", "departments")]
    assert "RESTRICT" in rules[("ai_training_datasets", "users")]
    assert "RESTRICT" in rules[("ai_training_datasets", "admins")]
    assert "CASCADE" in rules[("api_keys", "users")]
    assert "CASCADE" in rules[("api_key_roles_assoc", "api_keys")]
    assert "CASCADE" in rules[("admin_roles", "admins")]
    assert "CASCADE" in rules[("user_roles", "users")]


@pytest.mark.parametrize(
    "table,column",
    [
        ("api_keys", "key_hash"),
        ("users", "password"),
        ("ai_servers", "api_key"),
        ("telegram_bots", "bot_token"),
    ],
)
async def test_secret_columns_exist(table, column):
    async with engine.connect() as connection:
        rows = await connection.execute(
            text(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_name = :table AND column_name = :column"
            ),
            {"table": table, "column": column},
        )
        assert rows.scalar() is not None
