from dotenv import load_dotenv

load_dotenv()
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from api.v1 import (
    search as api_v1_search,
    webhook as api_v1_webhook,
    ai as api_v1_ai,
)
from api.v1.user import (
    api_key_roles as api_v1_user_api_key_roles,
    api_keys as api_v1_user_api_keys,
    auth as api_v1_user_auth,
    datasets as api_v1_user_datasets,
    categories as api_v1_user_categories,
    me as api_v1_user_me,
    permissions as api_v1_user_permissions,
    roles as api_v1_user_roles,
    telegram_bots as api_v1_user_telegram_bots,
    dashboard as api_v1_user_dashboard,
)
from api.v1.admin import (
    roles as api_v1_admin_roles,
    permissions as api_v1_admin_permissions,
    role_permissions as api_v1_admin_role_permissions,
    scopes as api_v1_admin_scopes,
    departments as api_v1_admin_departments,
    users as api_v1_admin_users,
    user_roles as api_v1_admin_user_roles,
    admins as api_v1_admin_admins,
    admin_roles as api_v1_admin_admin_roles,
    categories as api_v1_admin_categories,
    api_key_roles as api_v1_admin_api_key_roles,
    api_key_role_permissions as api_v1_admin_api_key_role_permissions,
    api_keys as api_v1_admin_api_keys,
    ai_training_datasets as api_v1_admin_ai_training_datasets,
    auth as api_v1_admin_auth,
    ai_servers as api_v1_admin_ai_servers,
    ai_models as api_v1_admin_ai_models,
    telegram_bots as api_v1_admin_telegram_bots,
    telegram_chats as api_v1_admin_telegram_chats,
    dashboard as api_v1_admin_dashboard,
    audit_logs as api_v1_admin_audit_logs,
    me as api_v1_admin_me,
)
from db.postgres import AsyncSessionLocal, engine
from core.config import settings
from core.cache import get_cache, RedisCache
from core.rate_limit import limiter, rate_limit_exceeded_handler
from services.embedding_service import embedding_service
from services.initial_data import format_seed_report, seed_initial_data
import os

# ChromaDB startup is disabled while the vector integration is paused.
# from db.chroma import init_chroma
from sqlalchemy import text
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 🚀 1. On server startup
    print("🚀 Starting server...")
    print("📦 Checking PostgreSQL connection...")
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        print("✅ Connected to PostgreSQL successfully!")
    except Exception as e:
        print(f"❌ Critical failure: Unable to connect to database: {e}")
        # 🟢 Raising the exception prevents the app from reaching yield and stops it immediately
        raise RuntimeError("Failed to connect to database. Shutting down.") from e

    # 🌱 Seed the permission catalog, the SUPER_ADMIN role and the system
    # administrator account. The seed is idempotent: it refreshes display
    # names, never touches an existing system account's password, and uses
    # an advisory lock so concurrent starts cannot race. A failure here is
    # fatal - the app must not serve half-seeded reference data.

    if settings.SEED_ON_STARTUP:
        try:
            async with AsyncSessionLocal() as session:
                report = await seed_initial_data(session)
                await session.commit()
            print(f"🌱 {format_seed_report(report)}")
        except Exception as e:
            print(f"❌ Critical failure: startup seed failed: {e}")
            raise RuntimeError("Failed to seed initial data. Shutting down.") from e
    # ChromaDB startup is intentionally disabled for now. The vector module
    # files stay in place; only the eager startup call is commented out.
    # try:
    #     # init_chroma()
    # except Exception as e:
    #     raise RuntimeError("Failed to start ChromaDB. Shutting down.") from e
    # 🚀 Load AI embedding model once at startup
    model_path = os.getenv(
        "LOCAL_MODEL_PATH",
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    )
    if model_path and os.path.isdir(model_path):
        try:
            embedding_service.initialize(model_path)
            print(f"✅ Embedding model loaded from {model_path}")
        except Exception as e:
            print(f"⚠️ Failed to load embedding model: {e}")
    else:
        print(f"⚠️ LOCAL_MODEL_PATH not set or invalid: {model_path}")

    # 🔴 Initialize Redis cache
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    # Normalize http:// to redis:// for the Redis wire protocol
    if redis_url.startswith("http://"):
        redis_url = "redis://" + redis_url[len("http://") :]
    try:
        from core.cache import initialize_cache

        initialize_cache(default_ttl=60)
        # The singleton instance is now configured with the real REDIS_URL
        # and REDIS_PASSWORD (embedded by build_redis_url in core.cache).
        print("✅ Redis cache initialized")
    except Exception as e:
        print(f"⚠️ Redis cache initialization failed (continuing without cache): {e}")

    yield  # 🟢 The app will not reach here if connection fails

    # 🚀 Load AI embedding model once at startup
    model_path = os.getenv(
        "LOCAL_MODEL_PATH",
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    )
    if model_path and os.path.isdir(model_path):
        try:
            embedding_service.initialize(model_path)
            print(f"✅ Embedding model loaded from {model_path}")
        except Exception as e:
            print(f"⚠️ Failed to load embedding model: {e}")
    else:
        print(f"⚠️ LOCAL_MODEL_PATH not set or invalid: {model_path}")

    # 🛑 2. On server shutdown
    print("🛑 Closing server and cleaning up connections...")
    await engine.dispose()
    # 🔴 Close Redis cache connection
    try:
        cache = await get_cache()
        await cache.close()
        print("✅ Redis cache connection closed.")
    except Exception as e:
        print(f"⚠️ Redis cache cleanup failed: {e}")
    print("✅ PostgreSQL connections closed successfully.")


app = FastAPI(
    title="Telegram Bot Management API",
    description="FastAPI platform for managing AI-powered Telegram bots, users, roles, permissions, API keys, and datasets.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",  # Swagger UI link
    redoc_url="/redoc",  # ReDoc link
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "*"
    ],  # In production, specify your domain e.g. ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Rate limiting (slowapi) -------------------------------------------------
# The default limit (settings.RATE_LIMIT_DEFAULT) is applied by the middleware
# to every route without an explicit decoration; the sensitive routes carry
# their own ``@limiter.limit(...)``. The 429 answer follows the project
# contract (see core/rate_limit.py).
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)


DASHBOARD_DIR = "admin_dash"
USER_DASHBOARD_DIR = "user_dash"

app.mount(
    "/admin/assets",
    StaticFiles(directory=os.path.join(DASHBOARD_DIR, "assets")),
    name="dashboard-assets",
)
app.mount(
    "/user/assets",
    StaticFiles(directory=os.path.join(USER_DASHBOARD_DIR, "assets")),
    name="user-dashboard-assets",
)


@app.get("/admin/{full_path:path}")
@app.get("/admin")
async def serve_dashboard(full_path: str = ""):
    file_path = os.path.join(DASHBOARD_DIR, full_path)
    # إذا كان الطلب لملف موجود فعلياً (مثل favicon.ico) أرجعه
    if full_path and os.path.isfile(file_path):
        return FileResponse(file_path)
    # غير ذلك أرجع index.html
    return FileResponse(os.path.join(DASHBOARD_DIR, "index.html"))


@app.get("/user/{full_path:path}")
@app.get("/user")
async def serve_user_dashboard(full_path: str = ""):
    file_path = os.path.join(USER_DASHBOARD_DIR, full_path)
    # إذا كان الطلب لملف موجود فعلياً (مثل favicon.ico) أرجعه
    if full_path and os.path.isfile(file_path):
        return FileResponse(file_path)
    # غير ذلك أرجع index.html
    return FileResponse(os.path.join(USER_DASHBOARD_DIR, "index.html"))


# api - v1
app.include_router(
    api_v1_search.router, prefix="/api/v1/search", tags=["Vector Search"]
)
app.include_router(api_v1_ai.router, prefix="/api/v1/ai", tags=["ai"])
# --- end-user panel -----------------------------------------------------
app.include_router(
    api_v1_user_auth.router,
    prefix="/api/v1/user/auth",
    tags=["user auth"],
)
app.include_router(
    api_v1_user_me.router,
    prefix="/api/v1/user/me",
    tags=["user me"],
)
app.include_router(
    api_v1_user_datasets.router,
    prefix="/api/v1/user/datasets",
    tags=["user datasets"],
)
app.include_router(
    api_v1_user_categories.router,
    prefix="/api/v1/user/categories",
    tags=["user categories"],
)
app.include_router(
    api_v1_user_api_keys.router,
    prefix="/api/v1/user/api-keys",
    tags=["user api keys"],
)
app.include_router(
    api_v1_user_api_key_roles.router,
    prefix="/api/v1/user/api-key-roles",
    tags=["user api key roles"],
)
app.include_router(
    api_v1_user_telegram_bots.router,
    prefix="/api/v1/user/telegram-bots",
    tags=["user telegram bots"],
)
app.include_router(
    api_v1_user_permissions.router,
    prefix="/api/v1/user/permissions",
    tags=["user permissions"],
)
app.include_router(
    api_v1_user_roles.router,
    prefix="/api/v1/user/roles",
    tags=["user roles"],
)
app.include_router(
    api_v1_user_dashboard.router,
    prefix="/api/v1/user/dashboard",
    tags=["user dashboard"],
)
# --- dashboard ----------------------------------------------------------
app.include_router(
    api_v1_admin_permissions.router,
    prefix="/api/v1/admin/permission",
    tags=["permission"],
)
app.include_router(
    api_v1_admin_roles.router, prefix="/api/v1/admin/role", tags=["roles"]
)
app.include_router(
    api_v1_admin_role_permissions.router,
    prefix="/api/v1/admin/role-permissions",
    tags=["role permissions"],
)
app.include_router(
    api_v1_admin_scopes.router,
    prefix="/api/v1/admin/scopes",
    tags=["scopes"],
)
app.include_router(
    api_v1_admin_departments.router,
    prefix="/api/v1/admin/departments",
    tags=["departments"],
)
app.include_router(
    api_v1_admin_users.router,
    prefix="/api/v1/admin/users",
    tags=["users"],
)
app.include_router(
    api_v1_admin_user_roles.router,
    prefix="/api/v1/admin/user-roles",
    tags=["user roles"],
)
app.include_router(
    api_v1_admin_admins.router,
    prefix="/api/v1/admin/admins",
    tags=["admin accounts"],
)
app.include_router(
    api_v1_admin_admin_roles.router,
    prefix="/api/v1/admin/admin-roles",
    tags=["admin roles"],
)
app.include_router(
    api_v1_admin_categories.router,
    prefix="/api/v1/admin/categories",
    tags=["categories"],
)
app.include_router(
    api_v1_admin_api_key_roles.router,
    prefix="/api/v1/admin/api-key-roles",
    tags=["api key roles"],
)
app.include_router(
    api_v1_admin_api_key_role_permissions.router,
    prefix="/api/v1/admin/api-key-role-permissions",
    tags=["api key role permissions"],
)
app.include_router(
    api_v1_admin_api_keys.router,
    prefix="/api/v1/admin/api-keys",
    tags=["api keys"],
)
app.include_router(
    api_v1_admin_ai_training_datasets.router,
    prefix="/api/v1/admin/ai-datasets",
    tags=["ai training datasets"],
)
app.include_router(
    api_v1_admin_ai_servers.router,
    prefix="/api/v1/admin/ai-servers",
    tags=["ai servers"],
)
app.include_router(
    api_v1_admin_ai_models.router,
    prefix="/api/v1/admin/ai-models",
    tags=["ai models"],
)
app.include_router(
    api_v1_admin_telegram_bots.router,
    prefix="/api/v1/admin/telegram-bots",
    tags=["telegram bots"],
)
app.include_router(
    api_v1_admin_telegram_chats.router,
    prefix="/api/v1/admin/telegram-chats",
    tags=["telegram chats"],
)
app.include_router(
    api_v1_admin_auth.router,
    prefix="/api/v1/admin/auth",
    tags=["admin auth"],
)
app.include_router(
    api_v1_admin_me.router,
    prefix="/api/v1/admin/me",
    tags=["admin me"],
)
app.include_router(
    api_v1_admin_dashboard.router,
    prefix="/api/v1/admin/dashboard",
    tags=["dashboard"],
)
app.include_router(
    api_v1_admin_audit_logs.router,
    prefix="/api/v1/admin/audit-logs",
    tags=["audit log"],
)
app.include_router(
    api_v1_webhook.router,
    prefix="/api/v1/webhook",
    tags=["webhook"],
)


@app.get("/", tags=["Health Check"])
async def root():
    return {
        "status": "online",
        "message": "Welcome",
        "docs": "/docs",
    }

