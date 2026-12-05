"""Shared pytest fixtures for the AI training dataset management API.

The suite runs against an ISOLATED database (`*_test`). It never touches the
development database configured in `.env`. The application modules read
`DATABASE_URL` at import time, so the environment variable is replaced here
BEFORE any project module is imported.
"""

import asyncio
import os
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import pytest

APP_ROOT = Path(__file__).resolve().parent.parent

# --- Load the application .env so we can derive the test database URL --------
from dotenv import load_dotenv  # noqa: E402

load_dotenv(APP_ROOT / ".env")

_DEV_URL = os.getenv("DATABASE_URL")
if not _DEV_URL:
    raise RuntimeError("DATABASE_URL is missing from .env - cannot configure tests.")

_TEST_DB_NAME = os.getenv("TEST_DATABASE_NAME", "ai_training_test")

if not _TEST_DB_NAME.endswith("_test"):
    raise RuntimeError(
        f"Refusing to run tests against a database that is not clearly a test "
        f"database: {_TEST_DB_NAME!r}. It must end with '_test'."
    )

_parsed = urlparse(_DEV_URL)
TEST_DATABASE_URL = urlunparse(_parsed._replace(path=f"/{_TEST_DB_NAME}"))

# Must happen before `db.postgres` is imported by any project module.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-automated-tests-only")
os.environ.setdefault("ALGORITHM", "HS256")
# The rate limiter is disabled for the whole suite; the dedicated rate-limit
# tests (tests/test_rate_limit.py) re-enable it on the limiter instance and
# reset its counters themselves. Memory storage keeps the counters inside
# the test process.
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("RATE_LIMIT_STORAGE_URI", "memory://")

import asyncpg  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import insert, select, text  # noqa: E402

import db.chroma  # noqa: E402
from db.postgres import AsyncSessionLocal, engine  # noqa: E402
from helper.utils import get_password_hash  # noqa: E402
from main import app  # noqa: E402
from models.reference import (  # noqa: E402
    Admin,
    ApiKeyRole,
    Category,
    Department,
    Permission,
    Role,
    Scope,
    User,
    admin_roles,
    role_permissions,
    user_roles,
)
from services.auth_service import create_principal_token  # noqa: E402
from core.permissions import ALL_PERMISSION_CODES, build_permission  # noqa: E402

ADMIN_PASSWORD = "Admin@12345"
USER_PASSWORD = "User@12345"

# The permissions the end-user role holds. They are the codes the user panel
# guards its routes with, so the seeded end user can exercise every one of
# them without touching the database from inside a test.
USER_PANEL_PERMISSION_CODES = (
    "user_view",
    "user_update",
    "user_password_update",
    "permission_view",
    "role_view",
    "dataset_view",
    "dataset_create",
    "dataset_update",
    "dataset_delete",
    "dataset_category_assign",
    "dataset_category_delete",
    "api_key_view",
    "api_key_create",
    "api_key_delete",
    "api_key_role_assign",
    "api_key_role_view",
    "telegram_bot_view",
    "telegram_bot_create",
    "telegram_bot_update",
    "telegram_bot_delete",
    "dashboard_view",
    "ai_chat_access",
)

# The permission codes come from the canonical catalog in the code, so the
# seeded rows and the routes cannot drift apart.
assert len(ALL_PERMISSION_CODES) == len(set(ALL_PERMISSION_CODES)), (
    "core.permissions.ALL_PERMISSION_CODES contains a duplicate code."
)

TRUNCATE_TABLES = [
    "audit_logs",
    "sessions",
    "telegram_chats",
    "telegram_bots",
    "ai_models",
    "ai_servers",
    "category_datasets_assoc",
    "ai_training_datasets",
    "api_key_roles_assoc",
    "api_key_role_permissions",
    "api_keys",
    "api_key_roles",
    "admin_roles",
    "user_roles",
    "role_permissions",
    "admins",
    "users",
    "roles",
    "permissions",
    "categories",
    "scopes",
    "departments",
]


# --------------------------------------------------------------------------
# Database bootstrap
# --------------------------------------------------------------------------
async def _connect_admin():
    parsed = urlparse(_DEV_URL)
    return await asyncpg.connect(
        user=parsed.username,
        password=parsed.password,
        host=parsed.hostname,
        port=parsed.port or 5432,
        database="postgres",
    )


def _ensure_test_database() -> None:
    """Create the isolated test database once, before pytest starts its loop."""

    async def _run() -> None:
        conn = await _connect_admin()
        try:
            exists = await conn.fetchval(
                "select 1 from pg_database where datname = $1", _TEST_DB_NAME
            )
            if not exists:
                await conn.execute(f'CREATE DATABASE "{_TEST_DB_NAME}"')
        finally:
            await conn.close()

    asyncio.run(_run())


_ensure_test_database()


@pytest_asyncio.fixture(autouse=True)
async def clean_database():
    """Truncate every application table before each test."""
    async with engine.begin() as conn:
        await conn.execute(
            text(
                "TRUNCATE TABLE "
                + ", ".join(TRUNCATE_TABLES)
                + " RESTART IDENTITY CASCADE"
            )
        )
    yield
    # pytest-asyncio runs every test in its own event loop. The engine's
    # connection pool would otherwise keep connections bound to the closed
    # loop of the previous test.
    await engine.dispose()


@pytest.fixture(scope="session")
def chroma_client(tmp_path_factory):
    """An isolated ChromaDB collection with a deterministic stub embedder."""
    from tests.chroma_stub import init_test_chroma

    tmp_path = tmp_path_factory.mktemp("chroma")
    init_test_chroma(tmp_path)
    yield db.chroma.knowledge_collection


@pytest.fixture(autouse=True)
def _reset_chroma(chroma_client):
    """Keep the vector store empty between tests."""
    from tests.chroma_stub import reset_test_chroma

    reset_test_chroma()
    yield


@pytest.fixture(autouse=True)
def embedding_stub(monkeypatch):
    """Initialise the embedding service with a deterministic stand-in.

    The real model is loaded by the application lifespan, which the suite
    does not run. The dataset write paths still call ``embed()``, so the
    service gets a tiny deterministic model instead of the SentenceTransformer.
    """

    class _Vector(list):
        """Mimics the ``tolist()`` of the model output."""

        def tolist(self):
            return list(self)

    class _StubModel:
        def encode(self, text):
            import hashlib

            digest = hashlib.sha256(text.encode("utf-8")).digest()
            base = [byte / 255.0 for byte in digest]
            return _Vector((base * 32)[:1024])

    from services.embedding_service import embedding_service

    monkeypatch.setattr(embedding_service, "_model", _StubModel(), raising=False)
    yield


@pytest.fixture(autouse=True)
def telegram_stub(monkeypatch):
    """Run every test against a stand-in for the Telegram Bot API.

    Registering a bot always talks to Telegram, so the client is replaced
    globally: the suite can never reach the internet by accident.
    """
    from tests.telegram_stub import install_telegram_stub

    return install_telegram_stub(monkeypatch)


@pytest.fixture(autouse=True)
def redis_stub(monkeypatch):
    """Run every test against an in-memory stand-in for Redis.

    The suite does not execute the application lifespan, so the cache is
    never initialized; the stub guarantees that even a lazily created
    client (``get_cache``) never opens a real connection. Every operation
    succeeds and behaves like an empty cache, exercising the "cache miss"
    path of the endpoints.
    """
    from core import cache as cache_module

    class _StubCache:
        async def get(self, key):
            return None

        async def set(self, key, value, ttl=None):
            return True

        async def delete(self, *keys):
            return len(keys)

        async def invalidate_prefix(self, prefix):
            return 0

        async def invalidate_prefixes(self, *prefixes):
            return 0

        async def close(self):
            return None

    async def _fake_get_cache():
        return _StubCache()

    monkeypatch.setattr(cache_module, "get_cache", _fake_get_cache)
    yield


@pytest_asyncio.fixture
async def db_session():
    async with AsyncSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client():
    """HTTP client bound to the ASGI app (lifespan is not executed)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://testserver"
    ) as http_client:
        yield http_client


# --------------------------------------------------------------------------
# Seed helpers
# --------------------------------------------------------------------------
async def _create_permission(session, code: str) -> Permission:
    permission = Permission(**build_permission(code))
    session.add(permission)
    await session.flush()
    return permission


async def seed_reference_data(session):
    """Create scopes, departments, categories and every known permission."""
    scope = Scope(code="general", name="General Scope")
    other_scope = Scope(code="branch_one", name="Branch One")
    department = Department(code="branch_hr", name="Human Resources")
    category = Category(name="Legal")

    session.add_all([scope, other_scope, department, category])
    await session.flush()

    # Bulk insert: one round trip instead of 57 individual inserts. The
    # column values come from the canonical catalog in the code.
    await session.execute(
        insert(Permission),
        [build_permission(code) for code in ALL_PERMISSION_CODES],
    )
    rows = (
        await session.execute(select(Permission).where(Permission.backend_code.in_(ALL_PERMISSION_CODES)))
    ).scalars().all()
    permissions = {row.backend_code: row for row in rows}

    await session.commit()
    return {
        "scope": scope,
        "other_scope": other_scope,
        "department": department,
        "category": category,
        "permissions": permissions,
    }


async def _create_admin(session, **kwargs) -> Admin:
    admin = Admin(**kwargs)
    session.add(admin)
    await session.flush()
    return admin


async def _create_user(session, **kwargs) -> User:
    user = User(**kwargs)
    session.add(user)
    await session.flush()
    return user


# bcrypt is intentionally slow; the hash is computed once and reused for the
# seeded accounts. The plain-text passwords stay known to the tests.
_ADMIN_HASH = get_password_hash(ADMIN_PASSWORD)
_USER_HASH = get_password_hash(USER_PASSWORD)


@pytest_asyncio.fixture
async def seeded(db_session):
    """Full RBAC fixture set.

    Admins and end users live in two different tables, so the fixture
    creates one of each:

    * ``admin``    -> dashboard account, role with every permission
    * ``limited``  -> dashboard account, role with only ``user_view``
    * ``no_perm``  -> dashboard account, role with no permission at all
    * ``inactive`` -> dashboard account with ``is_active = False``
    * ``regular``  -> end user, role with the user-panel permissions
    """
    data = await seed_reference_data(db_session)

    admin_role = Role(
        role_key="SUPER_ADMIN",
        role_name="Super Admin",
        applies_to="admin",
    )
    limited_role = Role(
        role_key="LIMITED_ADMIN",
        role_name="Limited Admin",
        applies_to="both",
    )
    no_perm_role = Role(
        role_key="NO_PERMISSIONS",
        role_name="No Permissions",
        applies_to="admin",
    )
    user_role = Role(
        role_key="REGULAR",
        role_name="Regular User",
        applies_to="user",
    )
    db_session.add_all([admin_role, limited_role, no_perm_role, user_role])
    await db_session.flush()

    for code, permission in data["permissions"].items():
        await db_session.execute(
            role_permissions.insert().values(
                role_id=admin_role.id, permission_id=permission.id
            )
        )
        if code == "user_view":
            await db_session.execute(
                role_permissions.insert().values(
                    role_id=limited_role.id, permission_id=permission.id
                )
            )
        if code in USER_PANEL_PERMISSION_CODES:
            await db_session.execute(
                role_permissions.insert().values(
                    role_id=user_role.id, permission_id=permission.id
                )
            )
    await db_session.flush()

    admin = await _create_admin(
        db_session,
        name="Admin User",
        username="adminuser",
        email="admin@example.com",
        password=_ADMIN_HASH,
        department_id=data["department"].id,
        scope_id=data["scope"].id,
        is_headquarter=True,
        is_active=True,
    )
    limited = await _create_admin(
        db_session,
        name="Limited Admin",
        username="limitedadmin",
        email="limited@example.com",
        password=_ADMIN_HASH,
        department_id=data["department"].id,
        scope_id=data["scope"].id,
        is_active=True,
    )
    no_perm = await _create_admin(
        db_session,
        name="No Permission Admin",
        username="nopermadmin",
        email="noperm@example.com",
        password=_ADMIN_HASH,
        department_id=data["department"].id,
        scope_id=data["scope"].id,
        is_active=True,
    )
    regular = await _create_user(
        db_session,
        name="Regular User",
        username="regularuser",
        email="user@example.com",
        password=_USER_HASH,
        department_id=data["department"].id,
        scope_id=data["scope"].id,
        is_active=True,
    )
    inactive = await _create_admin(
        db_session,
        name="Inactive Admin",
        username="inactiveadmin",
        email="inactive@example.com",
        password=_ADMIN_HASH,
        department_id=data["department"].id,
        scope_id=data["scope"].id,
        is_active=False,
    )

    await db_session.execute(
        admin_roles.insert().values(admin_id=admin.id, role_id=admin_role.id)
    )
    await db_session.execute(
        admin_roles.insert().values(admin_id=limited.id, role_id=limited_role.id)
    )
    await db_session.execute(
        admin_roles.insert().values(admin_id=no_perm.id, role_id=no_perm_role.id)
    )
    await db_session.execute(
        user_roles.insert().values(user_id=regular.id, role_id=user_role.id)
    )
    await db_session.execute(
        admin_roles.insert().values(admin_id=inactive.id, role_id=admin_role.id)
    )

    api_key_role = ApiKeyRole(role_key="SERVICE", role_name="Service Account")
    db_session.add(api_key_role)

    await db_session.commit()

    return {
        **data,
        "admin_role": admin_role,
        "limited_role": limited_role,
        "no_perm_role": no_perm_role,
        "user_role": user_role,
        "api_key_role": api_key_role,
        "admin": admin,
        "limited": limited,
        "no_perm": no_perm,
        "regular": regular,
        "inactive": inactive,
    }


def _token_for(principal) -> str:
    """Issue a token for the table the principal actually lives in.

    The token carries ``principal_type``; an admin token can never
    authenticate against the user API and the other way round.
    """
    if isinstance(principal, Admin):
        return create_principal_token(
            principal_type="admin",
            principal_id=principal.id,
            username=principal.username,
        )
    return create_principal_token(
        principal_type="user",
        principal_id=principal.id,
        username=principal.username,
    )


@pytest_asyncio.fixture
async def admin_headers(seeded) -> dict:
    return {"Authorization": f"Bearer {_token_for(seeded['admin'])}"}


@pytest_asyncio.fixture
async def limited_headers(seeded) -> dict:
    return {"Authorization": f"Bearer {_token_for(seeded['limited'])}"}


@pytest_asyncio.fixture
async def user_headers(seeded) -> dict:
    return {"Authorization": f"Bearer {_token_for(seeded['regular'])}"}


@pytest_asyncio.fixture
async def no_perm_headers(seeded) -> dict:
    """Admin-layer account whose role grants no permission at all."""
    return {"Authorization": f"Bearer {_token_for(seeded['no_perm'])}"}


@pytest_asyncio.fixture
async def inactive_headers(seeded) -> dict:
    return {"Authorization": f"Bearer {_token_for(seeded['inactive'])}"}


@pytest_asyncio.fixture
async def admin_token(seeded) -> str:
    return _token_for(seeded["admin"])
