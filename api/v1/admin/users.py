import re
from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from pydantic import (
    BaseModel,
    field_validator,
    ValidationInfo,
    Field,
    ConfigDict,
    model_validator,
)
import html
from sqlalchemy import select, func, or_, insert, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import (
    ApiKey as table_api_key,
    Session as table_session,
    User as table_user,
    Role as table_role,
    user_roles,
    Admin as SQLAlchemyAdmin,
)
from db.postgres import get_db
from typing import Annotated, Any, Literal
import math
from sqlalchemy.orm import selectinload, joinedload
from helper.utils import get_password_hash
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import apply_protection_flag, ensure_mutable
from core.cache import get_cache
import json


router = APIRouter()

# Cache key families for this resource: the paginated list, the single item
# lookup and the email/username searches share one invalidation root.
CACHE_LIST_PREFIX = "list:admin:users"
CACHE_ITEM_PREFIX = "item:admin:users"


class Department(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    # nullable in the database model
    note: str | None = None
    name: str
    code: str


class Scope(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str


class Role(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role_name: str
    role_key: str


class UserRole(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    role_id: int
    user_id: int


class User(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    username: str
    email: str
    department_id: int | None
    scope_id: int | None
    department: Department | None = None
    scope: Scope | None = None
    roles: list[Role] = []
    is_headquarter: bool
    is_active: bool
    # A protected end user is frozen: only a system account may edit the
    # profile, the password or the owned resources.
    is_protected: bool = False


class AddUser(BaseModel):
    name: str = Field(min_length=5, max_length=150, examples=["ghadeer abd alhameed"])
    username: str = Field(
        min_length=5,
        max_length=150,
        examples=["ghadeer"],
    )
    email: str = Field(
        max_length=150,
        examples=["gh@ex.co"],
    )
    password: str = Field(
        min_length=8,
        description=(
            "Password must be at least 8 characters long, "
            "contain at least one uppercase letter (A-Z), "
            "one lowercase letter (a-z), "
            "one digit (0-9), "
            "and exactly one special character from these: (@$!%*?&). "
            "Example: Strong@123"
        ),
        examples=["Strong@123"],
    )
    department_id: int = Field(ge=1)
    scope_id: int = Field(ge=1)
    is_headquarter: bool = Field(default=False)
    is_active: bool = Field(default=False)
    is_protected: bool = Field(default=False)

    model_config = ConfigDict(extra="forbid")

    @field_validator("password", mode="before")
    @classmethod
    def check_pattern_fields(cls, value: str, info: ValidationInfo) -> str:
        pattern = (
            r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$"
        )
        if not re.match(pattern, value):
            raise ValueError("Username does not match required conditions.")
        return value

    @field_validator("name", "username", "email", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            cleaned = value.strip()
            # Convert special characters like < > & " ' to safe HTML Entities
            if info.field_name == "email" or info.field_name == "username":
                cleaned = cleaned.lower()
            if info.field_name == "username":
                pattern = r"^(?!.*\.\.)(?!.*_)(?!^\.)(?!.*\.$)[a-z0-9._]+$"
                if not re.match(pattern, cleaned):
                    raise ValueError("Username does not match required conditions.")
            if info.field_name == "email":
                pattern = (
                    r"^(?!\.)[a-zA-Z0-9._%+-]+(?<!\.)@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
                )
                if not re.match(pattern, cleaned):
                    raise ValueError("Username does not match required conditions.")
            return html.escape(cleaned)
        return value


class EditUser(BaseModel):
    id: int
    name: str = Field(min_length=5, max_length=150, examples=["ghadeer abd alhameed"])
    email: str = Field(
        max_length=150,
        examples=["gh@ex.co"],
    )
    department_id: int = Field(ge=1)
    scope_id: int = Field(ge=1)
    is_headquarter: bool = Field(default=False)
    is_active: bool = Field(default=False)
    # Raising the protection (false -> true) is allowed for any caller with
    # this route's permission; lowering it needs the system account, and
    # ensure_mutable rejects that before this value is used.
    is_protected: bool | None = Field(default=None)

    model_config = ConfigDict(extra="forbid")

    @field_validator("name", "email", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            cleaned = value.strip()
            if info.field_name == "email":
                pattern = (
                    r"^(?!\.)[a-zA-Z0-9._%+-]+(?<!\.)@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
                )
                if not re.match(pattern, cleaned):
                    raise ValueError("Email does not match required conditions.")
                cleaned = cleaned.lower()
            return html.escape(cleaned)
        return value


class EditUserPassword(BaseModel):
    """An administrator resets the password of an account.

    The old password is not required: the administrator does not know it.
    The reset therefore invalidates every credential that was issued for the
    old password - the API keys of the account are deactivated in the same
    transaction.
    """

    id: int
    new_password: str = Field(
        min_length=8,
        description=(
            "Password must be at least 8 characters long, "
            "contain at least one uppercase letter (A-Z), "
            "one lowercase letter (a-z), "
            "one digit (0-9), "
            "and exactly one special character from these: (@$!%*?&). "
            "Example: Strong@123"
        ),
        examples=["Strong@123"],
    )
    confirm_password: str = Field(
        min_length=8,
        description=(
            "Password must be at least 8 characters long, "
            "contain at least one uppercase letter (A-Z), "
            "one lowercase letter (a-z), "
            "one digit (0-9), "
            "and exactly one special character from these: (@$!%*?&). "
            "Example: Strong@123"
        ),
        examples=["Strong@123"],
    )

    @field_validator("confirm_password", "new_password", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            pattern = (
                r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$"
            )
            if not re.match(pattern, value):
                raise ValueError("Password does not match required conditions.")
        return value

    @model_validator(mode="after")
    def verify_passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("New password and confirmation password do not match.")
        return self


class PaginationUser(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[User] = []


class ResponseUser(BaseModel):
    status: int
    message: str
    data: User | list[User] | PaginationUser | int | None = None


@router.get("/", response_model=ResponseUser)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="limit data"),
    ] = 10,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="user_view")),
    ] = None,
) -> ResponseUser:
    limit = int(limit)
    offset = (page - 1) * limit

    # --- Redis cache lookup (paginated users) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseUser.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    count_query = select(func.count()).select_from(table_user)
    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one()

    total_pages = math.ceil(total_count / limit)
    data_query = (
        select(table_user)
        .options(
            joinedload(table_user.department),
            joinedload(table_user.scope),
            selectinload(table_user.roles),
        )
        .limit(limit)
        .offset(offset)
    )
    data_result = await db.execute(data_query)
    data = data_result.unique().scalars().all()
    response = ResponseUser(
        status=200,
        message="success",
        data=PaginationUser(
            limit=limit,
            items=data,
            total_count=total_count,
            total_pages=total_pages,
            page=page,
        ),
    )

    # --- Store in Redis ---
    try:
        cache = await get_cache()
        await cache.set(cache_key, json.dumps(response.model_dump(mode="json")))
    except Exception:
        pass
    # --- End store ---
    return response


@router.get("/{id}", response_model=ResponseUser)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="user_view")),
    ] = None,
) -> ResponseUser:
    # --- Redis cache lookup (single user) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseUser.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = (
        select(table_user)
        .options(
            joinedload(table_user.department),
            joinedload(table_user.scope),
            selectinload(table_user.roles),
        )
        .where(table_user.id == id)
    )
    result = await db.execute(query)
    data = result.unique().scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    response = ResponseUser(status=200, message="success", data=data)

    # --- Store in Redis ---
    try:
        cache = await get_cache()
        await cache.set(
            cache_key,
            json.dumps(response.model_dump(mode="json")),
        )
    except Exception:
        pass
    # --- End store ---
    return response


@router.get("/email/{email}", response_model=ResponseUser)
async def get_by_email(
    db: Annotated[AsyncSession, Depends(get_db)],
    email: Annotated[
        str,
        Path(
            min_length=2,
            max_length=50,
        ),
    ],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="user_view")),
    ] = None,
) -> ResponseUser:
    pattern = r"^(?!\.)[a-zA-Z0-9._%+-]+(?<!\.)@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The entered email address is invalid or does not follow the correct format.",
        )

    # --- Redis cache lookup (user by email, normalized key) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:email:{email.strip().lower()}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseUser.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = (
        select(table_user)
        .options(
            joinedload(table_user.department),
            joinedload(table_user.scope),
            selectinload(table_user.roles),
        )
        .where(table_user.email == email)
    )
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User ${email} not found",
        )
    response = ResponseUser(status=200, message="success", data=data)

    # --- Store in Redis ---
    try:
        cache = await get_cache()
        await cache.set(
            cache_key,
            json.dumps(response.model_dump(mode="json")),
        )
    except Exception:
        pass
    # --- End store ---
    return response


@router.get("/username/{username}", response_model=ResponseUser)
async def get_by_username(
    db: Annotated[AsyncSession, Depends(get_db)],
    username: Annotated[
        str,
        Path(
            min_length=2,
            max_length=50,
        ),
    ],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="user_view")),
    ] = None,
) -> ResponseUser:
    pattern = r"^(?!.*\.\.)(?!.*_)(?!^\.)(?!.*\.$)[a-z0-9._]+$"
    if not re.match(pattern, username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The entered username is invalid or does not follow the correct format.",
        )

    # --- Redis cache lookup (user by username, normalized key) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:username:{username.strip().lower()}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseUser.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = (
        select(table_user)
        .options(
            joinedload(table_user.department),
            joinedload(table_user.scope),
            selectinload(table_user.roles),
        )
        .where(table_user.username == username)
    )
    result = await db.execute(query)
    data = result.unique().scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User ${username} not found",
        )
    response = ResponseUser(status=200, message="success", data=data)

    # --- Store in Redis ---
    try:
        cache = await get_cache()
        await cache.set(
            cache_key,
            json.dumps(response.model_dump(mode="json")),
        )
    except Exception:
        pass
    # --- End store ---
    return response


@router.post("/", response_model=ResponseUser)
async def add(
    item: AddUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="user_create")),
    ] = None,
) -> ResponseUser:
    query = select(table_user).where(
        or_(table_user.username == item.username, table_user.email == item.email)
    )
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if existing_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already registered in the system",
        )
    try:
        hashed_password = get_password_hash(item.password)
        new_data = table_user(
            name=item.name,
            username=item.username,
            email=item.email,
            password=hashed_password,
            department_id=item.department_id,
            scope_id=item.scope_id,
            is_headquarter=item.is_headquarter,
            is_active=item.is_active,
            is_protected=item.is_protected,
        )
        db.add(new_data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.USER_CREATED.value,
            target_resource="users",
            target_id=new_data.id,
            changes={
                "new": {
                    "name": new_data.name,
                    "username": new_data.username,
                    "email": new_data.email,
                    "department_id": new_data.department_id,
                    "scope_id": new_data.scope_id,
                    "is_headquarter": new_data.is_headquarter,
                    "is_active": new_data.is_active,
                }
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        smt = (
            select(table_user)
            .options(
                joinedload(table_user.department),
                joinedload(table_user.scope),
                selectinload(table_user.roles),
            )
            .where(table_user.id == new_data.id)
        )
        user_result = await db.execute(smt)
        refreshed_user = user_result.unique().scalar_one()
        # --- Invalidate the users list cache ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                "list:admin:api-keys",
                "item:admin:api-keys",
                "list:admin:telegram-bots",
                "item:admin:telegram-bots",
                "list:admin:datasets",
                "item:admin:datasets",
                "list:user:api-keys",
                "item:user:api-keys",
                "list:user:datasets",
                "item:user:datasets",
                "list:user:telegram-bots",
                "item:user:telegram-bots",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e
    return ResponseUser(
        data=refreshed_user,
        status=200,
        message="Item added successfully.",
    )


@router.patch("/", response_model=ResponseUser)
async def edit(
    item: EditUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="user_update")),
    ] = None,
) -> ResponseUser:
    query = (
        select(table_user)
        .options(
            joinedload(table_user.department),
            joinedload(table_user.scope),
            selectinload(table_user.roles),
        )
        .where(table_user.id == item.id)
    )
    result = await db.execute(query)
    existing_data = result.unique().scalar_one_or_none()
    if not existing_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID '{item.id}' not previously registered in the system.",
        )

    # Protected users answer to the system account only.
    ensure_mutable(existing_data, user, action="update", incoming=item)

    if existing_data.email != item.email:
        check_if_uniq_query = select(table_user).where(table_user.email == item.email)
        check_if_uniq_result = await db.execute(check_if_uniq_query)
        check_if_uniq_data = check_if_uniq_result.scalar_one_or_none()
        if check_if_uniq_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email '{item.email}' already registered in the system.",
            )
    old_values = {
        "name": existing_data.name,
        "email": existing_data.email,
        "department_id": existing_data.department_id,
        "scope_id": existing_data.scope_id,
        "is_headquarter": existing_data.is_headquarter,
        "is_active": existing_data.is_active,
    }
    existing_data.name = item.name
    existing_data.email = item.email
    existing_data.department_id = item.department_id
    existing_data.scope_id = item.scope_id
    existing_data.is_headquarter = item.is_headquarter
    existing_data.is_active = item.is_active
    apply_protection_flag(existing_data, item)
    new_values = {
        "name": existing_data.name,
        "email": existing_data.email,
        "department_id": existing_data.department_id,
        "scope_id": existing_data.scope_id,
        "is_headquarter": existing_data.is_headquarter,
        "is_active": existing_data.is_active,
    }

    try:
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.USER_UPDATED.value,
            target_resource="users",
            target_id=existing_data.id,
            changes={"old": old_values, "new": new_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the users cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                "list:admin:api-keys",
                "item:admin:api-keys",
                "list:admin:telegram-bots",
                "item:admin:telegram-bots",
                "list:admin:datasets",
                "item:admin:datasets",
                "list:user:api-keys",
                "item:user:api-keys",
                "list:user:datasets",
                "item:user:datasets",
                "list:user:telegram-bots",
                "item:user:telegram-bots",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---

    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e

    # The response model needs the related scope/department/roles. After a
    # commit they are expired, and loading them lazily here would fail with
    # MissingGreenlet, so the user is read again with eager loading.
    refreshed = await db.execute(
        select(table_user)
        .options(
            joinedload(table_user.department),
            joinedload(table_user.scope),
            selectinload(table_user.roles),
        )
        .where(table_user.id == item.id)
    )
    updated_user = refreshed.unique().scalar_one()

    return ResponseUser(
        data=updated_user,
        status=200,
        message="Item updated successfully.",
    )


@router.patch("/password", response_model=ResponseUser)
async def edit_password(
    item: EditUserPassword,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="user_password_update")),
    ] = None,
) -> ResponseUser:
    """Reset the password of an account.

    The administrator does not know the old password, so it is not required.
    Every credential that was issued together with the old password stops
    working: the API keys of the account are deactivated and its open
    sessions are revoked in the same transaction, so a leaked key or a
    leaked token cannot outlive the leaked password.
    """
    query = (
        select(table_user)
        .options(
            joinedload(table_user.department),
            joinedload(table_user.scope),
        )
        .where(table_user.id == item.id)
    )
    result = await db.execute(query)
    existing_data = result.unique().scalar_one_or_none()
    if not existing_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ID '{item.id}' not previously registered in the system.",
        )
    # A protected user cannot have its password reset by a regular admin.
    ensure_mutable(existing_data, user, action="update")
    hashed_password = get_password_hash(item.new_password)
    existing_data.password = hashed_password

    # The keys are invalidated in the same transaction as the reset, so the
    # two either both happen or neither does.
    await db.execute(
        update(table_api_key)
        .where(table_api_key.user_id == existing_data.id)
        .values(is_active=False)
    )

    # The open sessions of the account are closed as well: a refresh token
    # that was captured with the old password must not work any more.
    await db.execute(
        update(table_session)
        .where(
            table_session.user_id == existing_data.id,
            table_session.revoked_at.is_(None),
        )
        .values(revoked_at=func.now())
    )

    try:
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.USER_PASSWORD_UPDATED.value,
            target_resource="users",
            target_id=existing_data.id,
            changes={"new": {"action": "password_reset"}},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the users cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                "list:admin:api-keys",
                "item:admin:api-keys",
                "list:admin:telegram-bots",
                "item:admin:telegram-bots",
                "list:admin:datasets",
                "item:admin:datasets",
                "list:user:api-keys",
                "item:user:api-keys",
                "list:user:datasets",
                "item:user:datasets",
                "list:user:telegram-bots",
                "item:user:telegram-bots",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e

    # Re-read with eager loading so the response can be serialized without a
    # lazy load outside of a greenlet context.
    refreshed = await db.execute(
        select(table_user)
        .options(
            joinedload(table_user.department),
            joinedload(table_user.scope),
            selectinload(table_user.roles),
        )
        .where(table_user.id == item.id)
    )
    updated_user = refreshed.unique().scalar_one()

    return ResponseUser(
        data=updated_user,
        status=200,
        message="Item updated successfully.",
    )


@router.delete("/{id}", response_model=ResponseUser)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="user_delete")),
    ] = None,
) -> ResponseUser:
    query = select(table_user).where(table_user.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    ensure_mutable(data, user, action="delete")
    old_values = {
        "name": data.name,
        "username": data.username,
        "email": data.email,
        "department_id": data.department_id,
        "scope_id": data.scope_id,
        "is_headquarter": data.is_headquarter,
        "is_active": data.is_active,
    }
    try:
        await db.delete(data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.USER_DELETED.value,
            target_resource="users",
            target_id=data.id,
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the users cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                "list:admin:api-keys",
                "item:admin:api-keys",
                "list:admin:telegram-bots",
                "item:admin:telegram-bots",
                "list:admin:datasets",
                "item:admin:datasets",
                "list:user:api-keys",
                "item:user:api-keys",
                "list:user:datasets",
                "item:user:datasets",
                "list:user:telegram-bots",
                "item:user:telegram-bots",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---

    except IntegrityError as e:
        # The user is still referenced (for example by training datasets).
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "This user is still referenced by other records "
                "(for example training datasets) and cannot be deleted."
            ),
        ) from e
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred during deletion process.",
        ) from e
    return ResponseUser(
        status=200,
        message="Deleted successfully.",
        data=data.id,
    )
