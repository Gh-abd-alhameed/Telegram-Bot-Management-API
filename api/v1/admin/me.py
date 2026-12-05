"""The account of the authenticated admin.

This is the admin counterpart of ``GET /api/v1/user/me``. It verifies
the admin JWT and returns the current administrator's data.

JWT-only for the administration panel (no API keys on dashboard), so
this module uses ``get_current_active_admin`` from
``services.authorization`` directly.
"""

from operator import and_
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.v1.schemas.common import AdminInfo
from models.reference import (
    Admin,
    Permission as table_permission,
    admin_roles,
    role_permissions,
)
from services.authorization import get_current_active_admin
from sqlalchemy.ext.asyncio import AsyncSession
from db.postgres import get_db
from sqlalchemy import func, select, and_, or_

router = APIRouter()


class MeData(BaseModel):
    """The payload of the ``/me`` endpoint for the administration panel."""

    auth_type: str
    admin: AdminInfo


class ResponseMe(BaseModel):
    status: int = 200
    message: str = ""
    data: MeData | list[str] | None = None


@router.get("/", response_model=ResponseMe)
async def me(
    current_admin: Annotated[Admin, Depends(get_current_active_admin)],
) -> ResponseMe:
    """Return the authenticated admin.

    Verifies the admin JWT and returns the current administrator's
    data. A token minted for the user panel is rejected here with 401
    because the ``principal_type`` claim must be ``admin``.
    """
    return ResponseMe(
        status=200,
        message="success",
        data=MeData(
            auth_type="admin",
            admin=AdminInfo.model_validate(current_admin),
        ),
    )


@router.get("/permissions")
async def get_permissions_admin(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_admin: Annotated[Admin, Depends(get_current_active_admin)],
):
    stmt = (
        select(table_permission)
        .join(role_permissions, table_permission.id == role_permissions.c.permission_id)
        .join(admin_roles, role_permissions.c.role_id == admin_roles.c.role_id)
        .where(admin_roles.c.admin_id == current_admin.id)
        .distinct()  # لمنع تكرار الصلاحية إذا كانت موجودة في أكثر من دور يمتلكه المشرف
    )
    # 2. تنفيذ الاستعلام (إذا كنت تستخدم AsyncSession)
    result = await db.execute(stmt)
    # 3. استخراج قائمة كائنات الصلاحيات
    user_permissions = result.scalars().all()
    permission_codes = [perm.backend_code for perm in user_permissions]
    return ResponseMe(status=200, message="success", data=permission_codes)
