"""User-specific dashboard summary.

Read-only aggregate of the authenticated user's own resources.
Same contract structure as the admin dashboard, filtered to user_id.
"""
from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from db.postgres import get_db
from models.reference import (
    User,
    TelegramBot,
    TelegramChat,
    ApiKey,
    AiTrainingDatasets,
    Scope,
    Department,
    user_roles,
)
from services.unified_authorization import (
    require_unified_permission,
    AuthPrincipal,
    get_current_principal,
)
from core.cache import get_cache, KEY_PREFIX
from core.rate_limit import LIMIT_DASHBOARD, limiter
import json

router = APIRouter()


# --- Schemas matching contract ---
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
    datasets: KPIDatasets


class Breakdowns(BaseModel):
    bots_by_department: list[dict[str, int | str | bool]]
    datasets_by_source_type: dict[str, int]
    datasets_by_status: dict[str, int]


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
    scope: str = "user"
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


ALERT_CODES = [
    "inactive_telegram_bots",
    "telegram_bots_without_webhook",
    "inactive_api_keys",
    "datasets_not_verified",
    "datasets_failed_processing",
    "users_without_roles",
    "inactive_users",
]


async def _get_daily_counts(
    db: AsyncSession,
    column,
    days: int,
    end_date: datetime,
) -> list[TrendItem]:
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


# --- مسار لوحة التحكم ---
@router.get("/summary", response_model=DashboardResponse)
@limiter.limit(LIMIT_DASHBOARD)
async def summary(
    response: Response,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(require_unified_permission("dashboard_view"))],
    days: int = Query(7, ge=1, le=90),
    top: int = Query(5, ge=1, le=20),
):
    """Per-user dashboard summary, cached in Redis for 60 seconds.

    Rate limited to ``LIMIT_DASHBOARD`` per authenticated user principal;
    the Redis cache bounds the database load between hits.
    """
    user_id = user.id
    cache_key = f"dash:user:summary:{days}:{top}:{user_id}"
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

    start_time = datetime.now(timezone.utc)
    generated_at = datetime.now(timezone.utc)

    # 1. KPIs الأساسية للمستخدم
    u = await db.execute(select(User).where(User.id == user_id))
    user_row = u.scalar_one_or_none()
    if not user_row:
        raise HTTPException(status_code=401, detail="User not found")

    u_total = 1
    u_active = 1 if user_row.is_active else 0
    u_inactive = u_total - u_active
    u_active_pct = round((u_active / u_total * 100) if u_total else 0.0, 2)
    u_hq = 1 if user_row.is_headquarter else 0

    # Telegram Bots owned by user
    b_total = await db.scalar(
        select(func.count()).select_from(TelegramBot).where(TelegramBot.user_id == user_id)
    )
    b_active = await db.scalar(
        select(func.count())
        .select_from(TelegramBot)
        .where(TelegramBot.user_id == user_id)
        .where(TelegramBot.is_active.is_(True))
    )
    b_inactive = b_total - b_active
    b_active_pct = round((b_active / b_total * 100) if b_total else 0.0, 2)
    b_no_webhook = await db.scalar(
        select(func.count())
        .select_from(TelegramBot)
        .where(TelegramBot.user_id == user_id)
        .where(func.coalesce(TelegramBot.webhook_url, "") == "")
    )

    # Telegram Chats (always 0 per project caveat)
    c_total = 0
    c_active = 0
    c_inactive = 0
    c_active_pct = 0.0

    # API Keys owned by user
    k_total = await db.scalar(
        select(func.count()).select_from(ApiKey).where(ApiKey.user_id == user_id)
    )
    k_active = await db.scalar(
        select(func.count())
        .select_from(ApiKey)
        .where(ApiKey.user_id == user_id)
        .where(ApiKey.is_active.is_(True))
    )
    k_inactive = k_total - k_active
    k_active_pct = round((k_active / k_total * 100) if k_total else 0.0, 2)

    # Datasets owned by user
    d_docs = await db.scalar(
        select(func.count())
        .select_from(AiTrainingDatasets)
        .where(AiTrainingDatasets.user_id == user_id)
        .where(AiTrainingDatasets.parent_document_id.is_(None))
    )
    d_chunks = await db.scalar(
        select(func.count())
        .select_from(AiTrainingDatasets)
        .where(AiTrainingDatasets.user_id == user_id)
        .where(AiTrainingDatasets.parent_document_id.is_not(None))
    )
    d_failed = await db.scalar(
        select(func.count())
        .select_from(AiTrainingDatasets)
        .where(AiTrainingDatasets.user_id == user_id)
        .where(AiTrainingDatasets.processing_status == 2)
    )
    d_indexed = await db.scalar(
        select(func.count())
        .select_from(AiTrainingDatasets)
        .where(AiTrainingDatasets.user_id == user_id)
        .where(AiTrainingDatasets.content_vector.is_not(None))
    )
    d_chunks_per_doc = round((d_chunks / d_docs) if d_docs else 0.0, 2)

    # 2. Breakdowns (حوسب من قاعدة البيانات)
    scope_code = "unassigned"
    if user_row.scope_id:
        scope_row = await db.execute(select(Scope.code).where(Scope.id == user_row.scope_id))
        scope_code = scope_row.scalar_one_or_none() or "unassigned"
    users_by_scope = [{"scope": scope_code, "count": 1, "department": scope_code}]

    # bots_by_department (قائمة مبسطة بكل بوتات المستخدم - بدون تجميع)
    bots_q = await db.execute(
        select(TelegramBot.name, Department.code, TelegramBot.is_active)
        .select_from(TelegramBot)
        .where(TelegramBot.user_id == user_id)
        .outerjoin(Department, Department.id == TelegramBot.department_id)
        .order_by(TelegramBot.created_at.desc())
    )
    bots_by_department = [
        {"name": name, "department": dept if dept else "unassigned", "is_active": is_active}
        for name, dept, is_active in bots_q.all()
    ]

    # datasets_by_source_type (ملفات المصدر لأنواع البيانات)
    datasets_source_counts = {}
    src_rows = await db.execute(
        select(AiTrainingDatasets.data_source_type, func.count())
        .where(AiTrainingDatasets.user_id == user_id)
        .where(AiTrainingDatasets.parent_document_id.is_(None))
        .group_by(AiTrainingDatasets.data_source_type)
    )
    for src, cnt in src_rows.all():
        datasets_source_counts[src] = cnt

    # datasets_by_status
    datasets_status_map = {0: "pending", 1: "success", 2: "failed"}
    datasets_status_counts = {"pending": 0, "success": 0, "failed": 0, "unknown": 0}
    status_rows = await db.execute(
        select(AiTrainingDatasets.processing_status, func.count())
        .where(AiTrainingDatasets.user_id == user_id)
        .where(AiTrainingDatasets.parent_document_id.is_(None))
        .group_by(AiTrainingDatasets.processing_status)
    )
    for status_val, cnt in status_rows.all():
        key = datasets_status_map.get(status_val, "unknown")
        datasets_status_counts[key] = cnt

    # 3. Trends (المخطط الزمني - من قاعدة البيانات)
    bots_trend = await _get_daily_counts(
        db, TelegramBot.created_at, days, generated_at
    )
    keys_trend = await _get_daily_counts(
        db, ApiKey.created_at, days, generated_at
    )

    # 4. Recent (آخر تسجيلات)
    last_bot = await db.execute(
        select(TelegramBot.created_at)
        .where(TelegramBot.user_id == user_id)
        .where(TelegramBot.is_active.is_(True))
        .order_by(TelegramBot.created_at.desc())
        .limit(1)
    )
    last_bot_at = last_bot.scalar_one_or_none()

    last_key = await db.execute(
        select(ApiKey.created_at)
        .where(ApiKey.user_id == user_id)
        .where(ApiKey.is_active.is_(True))
        .order_by(ApiKey.created_at.desc())
        .limit(1)
    )
    last_key_at = last_key.scalar_one_or_none()

    recent = Recent(
        last_bot_registered_at=last_bot_at.isoformat() if last_bot_at else None,
        last_api_key_created_at=last_key_at.isoformat() if last_key_at else None,
    )

    # 5. Alerts (9 تنبيهات ثابتة + حساب ديناميكي)
    # users_without_roles: نتحقق من وجود دور للمستخدم
    users_no_roles = await db.scalar(
        select(func.count())
        .select_from(User)
        .where(User.id == user_id)
        .outerjoin(user_roles, user_roles.c.user_id == User.id)
        .where(user_roles.c.role_id.is_(None))
    )

    alerts = [
        Alert(code="inactive_telegram_bots", severity="warning", count=b_inactive),
        Alert(code="telegram_bots_without_webhook", severity="error", count=b_no_webhook),
        Alert(code="inactive_api_keys", severity="warning", count=k_inactive),
        Alert(code="datasets_not_verified", severity="info", count=max(0, d_docs - d_indexed)),
        Alert(code="datasets_failed_processing", severity="error", count=d_failed),
        Alert(code="users_without_roles", severity="warning", count=users_no_roles),
        Alert(code="inactive_users", severity="info", count=u_inactive),
    ]

    # تجهيز الاستجابة الموحدة
    elapsed_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Server-Timing"] = f"db;dur={elapsed_ms}"

    # تحديد نهاية النافذة الزمنية
    end_of_window = generated_at
    start_of_window = end_of_window - timedelta(days=days - 1)

    breakdowns = Breakdowns(
        users_by_scope=users_by_scope,
        bots_by_department=bots_by_department,
        datasets_by_source_type=datasets_source_counts,
        datasets_by_status=datasets_status_counts,
    )

    result = DashboardResponse(
        data=DashboardData(
            generated_at=generated_at.isoformat(),
            window=Window(
                days=days,
                start=start_of_window.date().isoformat(),
                end=end_of_window.date().isoformat(),
            ),
            kpis=KPIs(
                users=KPIUsers(
                    total=u_total,
                    active=u_active,
                    inactive=u_inactive,
                    active_pct=u_active_pct,
                    headquarters=u_hq,
                ),
                telegram_bots=KPITelegramBots(
                    total=b_total,
                    active=b_active,
                    inactive=b_inactive,
                    active_pct=b_active_pct,
                ),
                telegram_chats=KPITelegramChats(
                    total=c_total,
                    active=c_active,
                    inactive=c_inactive,
                    active_pct=c_active_pct,
                ),
                api_keys=KPIApiKeys(
                    total=k_total,
                    active=k_active,
                    inactive=k_inactive,
                    active_pct=k_active_pct,
                ),
                datasets=KPIDatasets(
                    documents=d_docs,
                    chunks=d_chunks,
                    chunks_per_document=d_chunks_per_doc,
                    indexed=d_indexed,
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