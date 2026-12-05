from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from pydantic import BaseModel, field_validator, ValidationInfo, Field, ConfigDict
import html
import json
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import Scope as table_scope, Admin as SQLAlchemyAdmin
from db.postgres import get_db
from typing import Annotated
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import apply_protection_flag, ensure_mutable
from core.cache import get_cache


router = APIRouter()

# Cache key families for this resource: the list, the single item and the
# code lookup share one invalidation root. Scope rows also feed the
# dashboard "users_by_scope" breakdown, so writes invalidate "dash:" too.
CACHE_LIST_PREFIX = "list:admin:scopes"
CACHE_ITEM_PREFIX = "item:admin:scopes"


class Scope(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    code: str
    is_protected: bool = False


class AddScope(BaseModel):
    name: str = Field(min_length=3, max_length=100, examples=["general"])
    code: str = Field(
        min_length=3,
        max_length=50,
        pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$",
        examples=["general"],
    )
    is_protected: bool = False

    model_config = ConfigDict(extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            # Convert special characters like < > & " ' to safe HTML Entities
            return html.escape(value.strip())
        return value


class EditScope(BaseModel):
    id: int = Field(gt=0, examples=[1], default=1)
    name: str = Field(min_length=3, max_length=100, examples=["general"])
    code: str = Field(
        min_length=3,
        max_length=50,
        pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$",
        examples=["general"],
    )
    is_protected: bool | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("code", "name", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            # Convert special characters like < > & " ' to safe HTML Entities
            return html.escape(value.strip())
        return value


class PaginationScope(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[Scope] = []


class ResponseScope(BaseModel):
    status: int
    message: str
    data: Scope | list[Scope] | PaginationScope | int | None = None


@router.get("/", response_model=ResponseScope)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="scope_view")),
    ] = None,
) -> ResponseScope:
    # --- Redis cache lookup (list of scopes) ---
    cache_key = CACHE_LIST_PREFIX
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseScope.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation: Redis failure never stops the endpoint
    # --- End cache lookup ---

    data_query = select(table_scope)
    data_result = await db.execute(data_query)
    data = data_result.scalars().all()
    response = ResponseScope(status=200, message="success", data=data)

    # --- Store in Redis ---
    try:
        cache = await get_cache()
        await cache.set(cache_key, json.dumps(response.model_dump(mode="json")))
    except Exception:
        pass
    # --- End store ---
    return response


@router.get("/{id}", response_model=ResponseScope)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="scope_view")),
    ] = None,
) -> ResponseScope:
    # --- Redis cache lookup (single scope) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseScope.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = select(table_scope).where(table_scope.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    response = ResponseScope(status=200, message="success", data=data)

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


@router.get("/code/{code}", response_model=ResponseScope)
async def get_by_code(
    db: Annotated[AsyncSession, Depends(get_db)],
    code: Annotated[
        str, Path(min_length=3, max_length=50, pattern="^[a-zA-Z][a-zA-Z_]+[a-zA-Z]$")
    ],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="scope_view")),
    ] = None,
) -> ResponseScope:
    # --- Redis cache lookup (scope by code, normalized) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:code:{code.strip().lower()}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseScope.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = select(table_scope).where(table_scope.code == code)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item  '{code}' not found in the system.",
        )
    response = ResponseScope(status=200, message="success", data=data)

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


@router.post("/", response_model=ResponseScope)
async def add(
    item: AddScope, 
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="scope_create")),
    ] = None,
) -> ResponseScope:
    query = select(table_scope).where(table_scope.code == item.code)
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if existing_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Code '{item.code}' already registered in the system.",
        )
    try:
        new_data = table_scope(
            name=item.name, code=item.code, is_protected=item.is_protected
        )
        db.add(new_data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.SCOPE_CREATED.value,
            target_resource="scopes",
            target_id=new_data.id,
            changes={"new": {
                "name": new_data.name,
                "code": new_data.code,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        await db.refresh(new_data)
        # --- Invalidate the scopes cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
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
    return ResponseScope(
        data=new_data,
        status=200,
        message="Item added successfully.",
    )


@router.put("/", response_model=ResponseScope)
async def edit(
    item: EditScope, 
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="scope_update")),
    ] = None,
) -> ResponseScope:
    query = select(table_scope).where(table_scope.id == item.id)
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if not existing_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"ID '{item.id}' not previously registered in the system.",
        )

    # Protected scopes answer to the system account only.
    ensure_mutable(existing_data, user, action="update", incoming=item)

    if existing_data.code != item.code:
        check_if_uniq_query = select(table_scope).where(table_scope.code == item.code)
        check_if_uniq_result = await db.execute(check_if_uniq_query)
        check_if_uniq_data = check_if_uniq_result.scalar_one_or_none()
        if check_if_uniq_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Code '{item.code}' already registered in the system.",
            )
    old_values = {
        "name": existing_data.name,
        "code": existing_data.code,
    }
    existing_data.name = item.name
    existing_data.code = item.code
    apply_protection_flag(existing_data, item)
    new_values = {
        "name": existing_data.name,
        "code": existing_data.code,
    }
    try:
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.SCOPE_UPDATED.value,
            target_resource="scopes",
            target_id=existing_data.id,
            changes={"old": old_values, "new": new_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        await db.refresh(existing_data)
        # --- Invalidate the scopes cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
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
    return ResponseScope(
        data=existing_data,
        status=200,
        message="Item updated successfully.",
    )


@router.delete("/{id}", response_model=ResponseScope)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="scope_delete")),
    ] = None,
) -> ResponseScope:
    query = select(table_scope).where(table_scope.id == id)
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
        "code": data.code,
    }
    try:
        await db.delete(data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.SCOPE_DELETED.value,
            target_resource="scopes",
            target_id=data.id,
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the scopes cache (list + details) + dashboard ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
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
        # The scope is still referenced by users or training datasets.
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "This scope is still referenced by other records "
                "(users or training datasets) and cannot be deleted."
            ),
        ) from e
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred during deletion process.",
        ) from e
    return ResponseScope(
        status=200,
        message=f"Item with ID '{id}' deleted successfully.",
        data=data.id,
    )
