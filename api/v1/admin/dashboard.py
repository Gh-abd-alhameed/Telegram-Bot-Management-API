from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.postgres import get_db

from models.reference import (
    Admin as table_admin,
    AiModel as table_ai_model,
    AiServer as table_ai_server,
    AiTrainingDatasets as table_dataset,
    ApiKey as table_api_key,
    Department as table_department,
    Scope as table_scope,
    TelegramBot as table_telegram_bot,
    TelegramChat as table_telegram_chat,
    User as table_user,
    user_roles,
)
from services.authorization import require_permission
import json

from core.cache import get_cache, KEY_PREFIX
from core.rate_limit import LIMIT_HEAVY_READ, limiter

router = APIRouter()

# --- Schemas مطابقة للعقد ---
class Window(BaseModel):
    days: int
    start: str
    end: str

class KPIUsers(BaseModel):
    total: int
    active: int
    inactive: int
    active_pct: float
    headquarters: int

class KPITelegramBots(BaseModel):
    total: int
    active: int
    inactive: int
    active_pct: float

class KPITelegramChats(BaseModel):
    total: int
    active: int
    inactive: int
    active_pct: float

class KPIApiKeys(BaseModel):
    total: int
    active: int
    inactive: int
    active_pct: float

class KPIAIServers(BaseModel):
    total: int
    active: int
    inactive: int
    active_pct: float

class KPIAIModels(BaseModel):
    total: int
    enabled: int
    disabled: int
    enabled_pct: float

class KPIDatasets(BaseModel):
    documents: int
    chunks: int
    chunks_per_document: float
    indexed: int

class KPIs(BaseModel):
    users: KPIUsers
    telegram_bots: KPITelegramBots
    telegram_chats: KPITelegramChats
    api_keys: KPIApiKeys
    ai_servers: KPIAIServers
    ai_models: KPIAIModels
    datasets: KPIDatasets

class Breakdowns(BaseModel):
    users_by_layer: dict[str, int]
    users_by_scope: list[dict[str, int | str]]
    bots_by_department: list[dict[str, int | str]]
    datasets_by_source_type: dict[str, int]
    datasets_by_status: dict[str, int]
    servers_by_provider: dict[str, int]
    models_by_capability: dict[str, int]
    models_by_owner: dict[str, int]

class TrendItem(BaseModel):
    date: str
    count: int

class Trends(BaseModel):
    telegram_bots: list[TrendItem]
    api_keys: list[TrendItem]

class Recent(BaseModel):
    last_bot_registered_at: str | None
    last_api_key_created_at: str | None

class Alert(BaseModel):
    code: str
    severity: str
    count: int

class DashboardData(BaseModel):
    schema_version: int = 1
    generated_at: str
    scope: str = "global"
    window: Window
    kpis: KPIs
    breakdowns: Breakdowns
    trends: Trends
    recent: Recent
    alerts: list[Alert]

class DashboardResponse(BaseModel):
    status: int = 200
    message: str = "success"
    data: DashboardData

# --- Helper لحساب الـ Trends اليومية ببساطة ---
async def _get_daily_counts(db: AsyncSession, column, days: int, end_date: datetime) -> list[TrendItem]:
    since = end_date - timedelta(days=days)
    day_col = func.date(func.timezone("UTC", column))
    
    rows = await db.execute(
        select(day_col, func.count())
        .where(column >= since)
        .group_by(day_col)
    )
    db_counts = {str(day): count for day, count in rows}
    
    result = []
    for i in range(days):
        d = (end_date - timedelta(days=days - 1 - i)).date()
        d_str = d.isoformat()
        result.append(TrendItem(date=d_str, count=db_counts.get(d_str, 0)))
    return result

# --- مسار الـ Dashboard ---
@router.get("/summary", response_model=DashboardResponse)
@limiter.limit(LIMIT_HEAVY_READ)
async def summary(
    response: Response,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(7, ge=1, le=90),
    top: int = Query(5, ge=1, le=20),
    admin: Annotated[table_admin, Depends(require_permission("dashboard_view"))] = None,
):
    """System-wide dashboard summary, cached in Redis for 60 seconds.

    Rate limited to ``LIMIT_HEAVY_READ`` per authenticated admin principal;
    the Redis cache bounds the database load between hits.
    """
    # --- Redis caching for admin dashboard ---
    cache_key = f"dash:admin:summary:{days}:{top}"
    try:
        cache_client = await get_cache()
        cached = await cache_client.get(cache_key)
        if cached is not None:
            cached_data = json.loads(cached)
            response.headers["Cache-Control"] = "private, no-store"
            response.headers["Server-Timing"] = "db;dur=0;cache=" + KEY_PREFIX
            return DashboardResponse.model_validate({
                "status": 200,
                "message": "success",
                "data": cached_data,
            })
    except Exception:
        pass  # graceful degradation: Redis failure never stops the endpoint
    # --- End Redis caching ---

    start_time = datetime.now(timezone.utc)
    generated_at = datetime.now(timezone.utc)
    
    # 1. KPIs الأساسية
    # Users ( admins + users )
    u_total_admins, u_active_admins, u_hq_admins = (await db.execute(
        select(
            func.count(table_admin.id),
            func.count(table_admin.id).filter(table_admin.is_active.is_(True)),
            func.count(table_admin.id).filter(table_admin.is_headquarter.is_(True))
        )
    )).one()
    u_total_users, u_active_users, u_hq_users = (await db.execute(
        select(
            func.count(table_user.id),
            func.count(table_user.id).filter(table_user.is_active.is_(True)),
            func.count(table_user.id).filter(table_user.is_headquarter.is_(True))
        )
    )).one()
    u_total = u_total_admins + u_total_users
    u_active = u_active_admins + u_active_users
    u_hq = u_hq_admins + u_hq_users
    u_inactive = u_total - u_active
    u_active_pct = round((u_active / u_total * 100) if u_total else 0.0, 2)

    # Telegram Bots
    b_total, b_active, b_no_webhook = (await db.execute(
        select(
            func.count(table_telegram_bot.id),
            func.count(table_telegram_bot.id).filter(table_telegram_bot.is_active.is_(True)),
            func.count(table_telegram_bot.id).filter(func.coalesce(table_telegram_bot.webhook_url, "") == "")
        )
    )).one()
    b_inactive = b_total - b_active
    b_active_pct = round((b_active / b_total * 100) if b_total else 0.0, 2)

    # Telegram Chats
    c_total, c_active = (await db.execute(
        select(
            func.count(table_telegram_chat.id),
            func.count(table_telegram_chat.id).filter(table_telegram_chat.is_active.is_(True))
        )
    )).one()
    c_inactive = c_total - c_active
    c_active_pct = round((c_active / c_total * 100) if c_total else 0.0, 2)

    # API Keys
    k_total, k_active = (await db.execute(
        select(
            func.count(table_api_key.id),
            func.count(table_api_key.id).filter(table_api_key.is_active.is_(True))
        )
    )).one()
    k_inactive = k_total - k_active
    k_active_pct = round((k_active / k_total * 100) if k_total else 0.0, 2)

    # AI Servers (جديد)
    s_total, s_active = (await db.execute(
        select(
            func.count(table_ai_server.id),
            func.count(table_ai_server.id).filter(table_ai_server.is_active.is_(True))
        )
    )).one()
    s_inactive = s_total - s_active
    s_active_pct = round((s_active / s_total * 100) if s_total else 0.0, 2)

    # AI Models
    m_total, m_enabled = (await db.execute(
        select(
            func.count(table_ai_model.id),
            func.count(table_ai_model.id).filter(table_ai_model.is_enabled.is_(True))
        )
    )).one()
    m_disabled = m_total - m_enabled
    m_enabled_pct = round((m_enabled / m_total * 100) if m_total else 0.0, 2)

    # Datasets (مع chunks_per_document و indexed)
    d_docs, d_chunks, d_failed, d_indexed = (await db.execute(
        select(
            func.count().filter(table_dataset.parent_document_id.is_(None)),
            func.count().filter(table_dataset.parent_document_id.is_not(None)),
            func.count().filter(table_dataset.processing_status == 2),
            func.count().filter(table_dataset.content_vector.is_not(None))
        )
    )).one()
    d_chunks_per_doc = round((d_chunks / d_docs) if d_docs else 0.0, 2)

    # 2. Breakdowns (توزيعات سريعة)
    # users_by_layer (جديد) - يشمل كلا الجدولين (admins + users)
    admin_count = await db.scalar(select(func.count(table_admin.id)))
    user_count = await db.scalar(select(func.count(table_user.id)))
    users_by_layer = {"admin": admin_count, "user": user_count}

    # users_by_scope (يحتاج تضمين كلا الجدولين)
    # استعلام لحساب النطاقات للإداريين
    admin_scopes_q = await db.execute(
        select(func.coalesce(table_scope.code, "unassigned"), func.count(table_admin.id))
        .select_from(table_admin)
        .outerjoin(table_scope, table_scope.id == table_admin.scope_id)
        .group_by(table_scope.code)
    )
    # استعلام لحساب النطاقات للإخوة المستخدمين
    user_scopes_q = await db.execute(
        select(func.coalesce(table_scope.code, "unassigned"), func.count(table_user.id))
        .select_from(table_user)
        .where(table_user.is_active.is_(True))  # فقط النشطين للحسابات
        .outerjoin(table_scope, table_scope.id == table_user.scope_id)
        .group_by(table_scope.code)
    )
    # دمج الأرقام
    scope_counts = {}
    for scope, count in admin_scopes_q.all():
        scope_counts[scope] = scope_counts.get(scope, 0) + count
    for scope, count in user_scopes_q.all():
        scope_counts[scope] = scope_counts.get(scope, 0) + count
    # الترتيب والتنفيذ
    sorted_scopes = sorted(scope_counts.items(), key=lambda x: x[1], reverse=True)[:top]
    users_by_scope = [{"scope": s, "count": c} for s, c in sorted_scopes]

    # bots_by_department (موجود)
    depts_q = await db.execute(
        select(func.coalesce(table_department.code, "unassigned"), func.count(table_telegram_bot.id))
        .select_from(table_telegram_bot)
        .where(table_telegram_bot.is_active.is_(True))
        .outerjoin(table_department, table_department.id == table_telegram_bot.department_id)
        .group_by(table_department.code)
        .order_by(func.count(table_telegram_bot.id).desc())
        .limit(top)
    )
    bots_by_department = [{"department": dept, "count": count} for dept, count in depts_q.all()]

    # 3. Trends (المخطط الزمني)
    bots_trend = await _get_daily_counts(db, table_telegram_bot.created_at, days, generated_at)
    keys_trend = await _get_daily_counts(db, table_api_key.created_at, days, generated_at)

    # 4. Recent (آخر تسجيلات)
    last_bot = await db.execute(
        select(table_telegram_bot.created_at)
        .where(table_telegram_bot.is_active.is_(True))
        .order_by(table_telegram_bot.created_at.desc())
        .limit(1)
    )
    last_bot_at = last_bot.scalar_one_or_none()

    last_key = await db.execute(
        select(table_api_key.created_at)
        .where(table_api_key.is_active.is_(True))
        .order_by(table_api_key.created_at.desc())
        .limit(1)
    )
    last_key_at = last_key.scalar_one_or_none()

    recent = Recent(
        last_bot_registered_at=last_bot_at.isoformat() if last_bot_at else None,
        last_api_key_created_at=last_key_at.isoformat() if last_key_at else None
    )

    # 5. Alerts (9 تنبيهات ثابتة) + حساب الحقول الديناميكي
    inactive_users_count = u_total - u_active
    users_no_roles = await db.scalar(
        select(func.count())
        .select_from(table_user)
        .where(table_user.is_active.is_(True))
        .outerjoin(user_roles, user_roles.c.user_id == table_user.id)
        .where(user_roles.c.role_id.is_(None))
    )
    inactive_ai_servers_count = s_total - s_active
    disabled_ai_models_count = m_total - m_enabled
    datasets_not_verified = await db.scalar(
        select(func.count())
        .where(table_dataset.parent_document_id.is_(None))
        .where(table_dataset.is_verified_for_training.is_(False))
    )

    # حاسبة الحقول الديناميكية من قاعدة البيانات
    datasets_status_map = {0: "pending", 1: "success", 2: "failed"}
    datasets_status_counts = {"pending": 0, "success": 0, "failed": 0, "unknown": 0}
    status_rows = await db.execute(
        select(table_dataset.processing_status, func.count())
        .where(table_dataset.parent_document_id.is_(None))
        .group_by(table_dataset.processing_status)
    )
    for status_val, cnt in status_rows.all():
        key = datasets_status_map.get(status_val, "unknown")
        datasets_status_counts[key] = cnt

    datasets_source_counts = {}
    src_rows = await db.execute(
        select(table_dataset.data_source_type, func.count())
        .where(table_dataset.parent_document_id.is_(None))
        .group_by(table_dataset.data_source_type)
    )
    for src, cnt in src_rows.all():
        datasets_source_counts[src] = cnt

    servers_providers = {}
    srv_rows = await db.execute(
        select(table_ai_server.provider_type, func.count())
        .group_by(table_ai_server.provider_type)
    )
    for prov, cnt in srv_rows.all():
        servers_providers[prov] = cnt

    models_capability = {}
    cap_rows = await db.execute(
        select(table_ai_model.model_capability, func.count())
        .group_by(table_ai_model.model_capability)
    )
    for cap, cnt in cap_rows.all():
        models_capability[cap] = cnt

    models_owner = {}
    own_rows = await db.execute(
        select(table_ai_model.owned_by, func.count())
        .group_by(table_ai_model.owned_by)
    )
    for own, cnt in own_rows.all():
        models_owner[own] = cnt

    breakdowns = Breakdowns(
        users_by_layer=users_by_layer,
        users_by_scope=users_by_scope,
        bots_by_department=bots_by_department,
        datasets_by_source_type=datasets_source_counts,
        datasets_by_status=datasets_status_counts,
        servers_by_provider=servers_providers,
        models_by_capability=models_capability,
        models_by_owner=models_owner,
    )

    alerts = [
        Alert(code="inactive_telegram_bots", severity="warning", count=b_inactive),
        Alert(code="telegram_bots_without_webhook", severity="error", count=b_no_webhook),
        Alert(code="inactive_api_keys", severity="warning", count=k_inactive),
        Alert(code="inactive_ai_servers", severity="warning", count=inactive_ai_servers_count),
        Alert(code="disabled_ai_models", severity="info", count=disabled_ai_models_count),
        Alert(code="datasets_not_verified", severity="info", count=datasets_not_verified),
        Alert(code="datasets_failed_processing", severity="error", count=d_failed),
        Alert(code="users_without_roles", severity="warning", count=users_no_roles),
        Alert(code="inactive_users", severity="info", count=inactive_users_count),
    ]

    # تجهيز الاستجابة الموحدة
    elapsed_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Server-Timing"] = f"db;dur={elapsed_ms}"

    # تحديد نهاية النافذة الزمنية
    end_of_window = generated_at
    start_of_window = end_of_window - timedelta(days=days - 1)

    result = DashboardResponse(
        data=DashboardData(
            generated_at=generated_at.isoformat(),
            window=Window(days=days, start=start_of_window.date().isoformat(), end=end_of_window.date().isoformat()),
            kpis=KPIs(
                users=KPIUsers(
                    total=u_total,
                    active=u_active,
                    inactive=u_inactive,
                    active_pct=u_active_pct,
                    headquarters=u_hq
                ),
                telegram_bots=KPITelegramBots(
                    total=b_total,
                    active=b_active,
                    inactive=b_inactive,
                    active_pct=b_active_pct
                ),
                telegram_chats=KPITelegramChats(
                    total=c_total,
                    active=c_active,
                    inactive=c_inactive,
                    active_pct=c_active_pct
                ),
                api_keys=KPIApiKeys(
                    total=k_total,
                    active=k_active,
                    inactive=k_inactive,
                    active_pct=k_active_pct
                ),
                ai_servers=KPIAIServers(
                    total=s_total,
                    active=s_active,
                    inactive=s_inactive,
                    active_pct=s_active_pct
                ),
                ai_models=KPIAIModels(
                    total=m_total,
                    enabled=m_enabled,
                    disabled=m_disabled,
                    enabled_pct=m_enabled_pct
                ),
                datasets=KPIDatasets(
                    documents=d_docs,
                    chunks=d_chunks,
                    chunks_per_document=d_chunks_per_doc,
                    indexed=d_indexed
                ),
            ),
            breakdowns=breakdowns,
            trends=Trends(
                telegram_bots=bots_trend,
                api_keys=keys_trend,
            ),
            recent=recent,
            alerts=alerts,
        )
    )

    # --- Cache the result to Redis ---
    try:
        cache_client = await get_cache()
        await cache_client.set(cache_key, json.dumps(result.model_dump(mode="json")))
    except Exception:
        pass  # graceful degradation
    # --- End cache ---

    return result
