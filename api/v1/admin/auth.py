import html
import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from db.postgres import get_db
from helper.utils import verify_password
from models.reference import Admin
from services.auth_service import create_principal_token
from services.audit_service import _audit
from core.enums import AuditAction
from services.session_service import (
    create_session,
    find_session,
    revoke_session,
    rotate_session,
)
from core.config import settings
from core.rate_limit import LIMIT_AUTH_LOGIN, LIMIT_AUTH_REFRESH, LIMIT_AUTH_LOGOUT, limiter
from api.v1.schemas.common import (
    AdminInfo,
    LogoutRequest,
    RefreshRequest,
    RoleInfo,
    ScopeInfo,
    TokenPair,
)


router = APIRouter()


class LoginRequest(BaseModel):
    username: str = Field(
        min_length=2,
        max_length=150,
        examples=["ghadeer"],
    )
    password: str = Field(
        min_length=8,
        max_length=255,
        examples=["Strong@123"],
    )

    @field_validator("username", mode="before")
    @classmethod
    def validate_username(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            cleaned = value.strip().lower()
            pattern = r"^(?!.*\.\.)(?!.*_)(?!^\.)(?!.*\.$)[a-z0-9._]+$"
            if not re.match(pattern, cleaned):
                raise ValueError("Username does not match required conditions.")
            return html.escape(cleaned)
        return value

    @field_validator("password", mode="before")
    @classmethod
    def validate_password(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            pattern = (
                r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])"
                r"[A-Za-z\d@$!%*?&]{8,}$"
            )
            if not re.match(pattern, value):
                raise ValueError(
                    "Password does not match required conditions. It must "
                    "contain at least 8 characters, one uppercase letter, "
                    "one lowercase letter, one digit, and one special "
                    "character (@$!%*?&)."
                )
        return value


class LoginResponse(TokenPair):
    user: AdminInfo


class ResponseAuth(BaseModel):
    status: int = 200
    message: str = ""
    data: LoginResponse | int | None = None


class ResponseRefresh(BaseModel):
    status: int = 200
    message: str = ""
    data: TokenPair | None = None


class ResponseLogout(BaseModel):
    status: int = 200
    message: str = ""
    data: bool = False


@router.post("/login", response_model=ResponseAuth)
@limiter.limit(LIMIT_AUTH_LOGIN)
async def login(
    login_data: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    response: Response,
) -> ResponseAuth:
    """Authenticate an admin and issue a dashboard JWT.

    The token carries ``principal_type="admin"`` and ``admin_id``. The user
    API rejects it even if a user with the same numeric id exists.

    The response holds the access token and a refresh token. The refresh
    token is shown once, here, and can be exchanged for a new pair of
    tokens later.

    Rate limited to ``LIMIT_AUTH_LOGIN`` per IP address (no principal exists
    yet at this point, so the counters key on the caller's address).
    """
    
    result = await db.execute(
        select(Admin)
        .options(
            joinedload(Admin.scope),
            joinedload(Admin.department),
            selectinload(Admin.roles),
        )
        .where(Admin.username == login_data.username)
    )
    admin = result.unique().scalar_one_or_none()

    if not admin or not verify_password(login_data.password, admin.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid login credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin account is inactive.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_principal_token(
        principal_type="admin",
        principal_id=admin.id,
        username=admin.username,
    )
    refresh_token, _session = await create_session(
        db,
        principal_type="admin",
        principal_id=admin.id,
    )

    await _audit(
        db,
        actor_type="admin",
        actor_id=admin.id,
        action=AuditAction.USER_LOGIN.value,
        target_resource="admins",
        target_id=admin.id,
        changes={"new": {"username": admin.username}},
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        status_code=200,
    )
    await db.commit()

    return ResponseAuth(
        status=200,
        message="Login successful.",
        data=LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
            user=AdminInfo.model_validate(admin),
        ),
    )


@router.post("/refresh", response_model=ResponseRefresh)
@limiter.limit(LIMIT_AUTH_REFRESH)
async def refresh(
    refresh_data: RefreshRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    response: Response,
) -> ResponseRefresh:
    """Exchange a refresh token for a new pair of tokens.

    The refresh token is rotated: the token that was presented stops
    working immediately, so a captured refresh token is usable at most
    once.

    Rate limited to ``LIMIT_AUTH_REFRESH`` per IP address.
    """
    session = await find_session(db, refresh_data.refresh_token)

    if session.admin_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The refresh token is not valid.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    admin = (
        await db.execute(select(Admin).where(Admin.id == session.admin_id))
    ).unique().scalar_one_or_none()

    if admin is None or not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The refresh token is not valid.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token, new_refresh_token, _session = await rotate_session(
        db,
        raw_refresh_token=refresh_data.refresh_token,
        principal_type="admin",
        principal_id=admin.id,
        username=admin.username,
    )

    await _audit(
        db,
        actor_type="admin",
        actor_id=admin.id,
        action=AuditAction.TOKEN_REFRESH.value,
        target_resource="sessions",
        target_id=_session.id,
        changes={"new": {"action": "refresh_token_rotated"}},
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        status_code=200,
    )
    await db.commit()

    return ResponseRefresh(
        status=200,
        message="Token refreshed successfully.",
        data=TokenPair(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        ),
    )


@router.post("/logout", response_model=ResponseLogout)
@limiter.limit(LIMIT_AUTH_LOGOUT)
async def logout(
    logout_data: LogoutRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    response: Response,
) -> ResponseLogout:
    """Close a session.

    The refresh token is revoked, so it cannot be exchanged any more. The
    access token that was issued with it stays valid until it expires,
    which is the usual behaviour of a stateless token.

    Rate limited to ``LIMIT_AUTH_LOGOUT`` per IP address.
    """
    revoked = await revoke_session(db, logout_data.refresh_token)

    await _audit(
        db,
        actor_type=None,
        actor_id=None,
        action=AuditAction.TOKEN_REVOKE.value,
        target_resource="sessions",
        target_id=None,
        changes={"new": {"revoked": revoked}},
        ip_address=request.client.host,
        user_agent=request.headers.get("user-agent"),
        status_code=200,
    )
    await db.commit()

    return ResponseLogout(
        status=200,
        message="Logged out successfully.",
        data=revoked,
    )
