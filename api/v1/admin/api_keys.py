from fastapi import APIRouter, Depends, HTTPException, status, Query, Path, Request
import html
import json
import secrets
from sqlalchemy import select, func, insert, and_, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload
from models.reference import (
    ApiKey as table_api_key,
    ApiKeyRole as table_api_key_role,
    User as table_user,
    api_key_roles_assoc,
    Admin as SQLAlchemyAdmin,
)
from db.postgres import get_db
from helper.utils import hash_api_key
from services.api_key_service import resolve_expires_at
from services.audit_service import _audit
from core.enums import AuditAction
from typing import Annotated, Literal
from services.authorization import require_permission
from services.protection import ensure_mutable
import math
from datetime import datetime
from core.cache import get_cache

from api.v1.schemas.api_keys import (
    AddApiKey,
    ApiKey,
    ApiKeyRoleResponse,
    AssignRoleToKeySchema,
    CreatedApiKey,
    PaginationApiKeys,
    ResponseApiKey,
)

router = APIRouter()

# Cache key families for this resource. API key rows feed the dashboard
# KPIs, so every write also invalidates the dashboard aggregates.
CACHE_LIST_PREFIX = "list:admin:api-keys"
CACHE_ITEM_PREFIX = "item:admin:api-keys"


@router.get("/", response_model=ResponseApiKey)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[
        Literal[10, 25, 50, 100, 1000, "10", "25", "50", "100", "1000"],
        Query(description="limit data"),
    ] = 10,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_view")),
    ] = None,
) -> ResponseApiKey:
    
    limit = int(limit)
    # --- Redis cache lookup (list of API keys) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseApiKey.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    offset = (page - 1) * limit

    # joinedload -> user (single relationship) | selectinload -> roles (many-to-many)
    data_query = (
        select(table_api_key)
        .options(joinedload(table_api_key.user), selectinload(table_api_key.roles))
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(data_query)
    data = result.unique().scalars().all()

    count_query = select(func.count()).select_from(table_api_key)
    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one()
    total_pages = math.ceil(total_count / limit)

    response = ResponseApiKey(
        status=200,
        message="success",
        data=PaginationApiKeys(
            total_count=total_count,
            page=page,
            limit=limit,
            total_pages=total_pages,
            items=data,
        ),
    )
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


@router.get("/{id}", response_model=ResponseApiKey)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_view")),
    ] = None,
) -> ResponseApiKey:
    # --- Redis cache lookup (single API key) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseApiKey.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = (
        select(table_api_key)
        .options(joinedload(table_api_key.user), selectinload(table_api_key.roles))
        .where(table_api_key.id == id)
    )
    result = await db.execute(query)
    data = result.unique().scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Key with ID '{id}' not found in the system.",
        )
    response = ResponseApiKey(status=200, message="success", data=data)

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


@router.post("/", response_model=ResponseApiKey)
async def add(
    item: AddApiKey,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_create")),
    ] = None,
) -> ResponseApiKey:
    # Verify user exists in users table before creating key (avoid 500 from FK)
    user_query = select(table_user).where(table_user.id == item.user_id)
    user_result = await db.execute(user_query)
    user_exists = user_result.scalar_one_or_none()
    if not user_exists:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID '{item.user_id}' not found in the system.",
        )

    try:
        # 1. Generate a cryptographically secure random raw key (43 chars) - cannot be guessed or predicted
        raw_key = secrets.token_urlsafe(32)
        # 2. Store the SHA-256 digest of the raw key - the original key is
        #    never stored in the database
        new_key = table_api_key(
            user_id=item.user_id,
            name=item.name,
            key_hash=hash_api_key(raw_key),
            expires_at=resolve_expires_at(item.expiry),
            is_protected=item.is_protected,
        )
        db.add(new_key)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.API_KEY_CREATED.value,
            target_resource="api_keys",
            target_id=new_key.id,
            # The raw key and its digest are secrets and are never logged.
            changes={
                "new": {
                    "name": new_key.name,
                    "user_id": new_key.user_id,
                    "expires_at": str(new_key.expires_at)
                    if new_key.expires_at
                    else None,
                }
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=201,
        )
        await db.commit()

        # --- Invalidate the API keys list cache ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                f"list:user:api-keys:{new_key.user_id}:",
                f"item:user:api-keys:{new_key.user_id}:",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---

        await db.refresh(new_key)

        # 3. Return the raw key only once in the response
        #    After this moment it cannot be retrieved - the client must save it immediately
        created = CreatedApiKey(
            id=new_key.id,
            user_id=new_key.user_id,
            name=new_key.name,
            is_active=new_key.is_active,
            expires_at=new_key.expires_at,
            created_at=new_key.created_at,
            is_protected=new_key.is_protected,
            roles=[],
            key=raw_key,
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e
    return ResponseApiKey(
        status=200,
        message="Key created successfully. ⚠️ Key is displayed only once - save it now!",
        data=created,
    )


@router.delete("/{id}", response_model=ResponseApiKey)
async def delete_key(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_delete")),
    ] = None,
) -> ResponseApiKey:
    # Get the key before deletion (to return ID in data if deletion succeeds)
    key_query = select(table_api_key).where(table_api_key.id == id)
    key_result = await db.execute(key_query)
    key = key_result.scalar_one_or_none()
    if not key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Key with ID '{id}' not found in the system.",
        )

    # A protected key answers to the system account only.
    ensure_mutable(key, user, action="delete")

    try:
        await db.delete(key)
        await db.flush()

        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.API_KEY_DELETED.value,
            target_resource="api_keys",
            target_id=key.id,
            changes={
                "old": {
                    "name": key.name,
                    "user_id": key.user_id,
                    "is_active": key.is_active,
                    "expires_at": str(key.expires_at) if key.expires_at else None,
                }
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the API keys list cache ---
        try:
            cache = await get_cache()
            await cache.invalidate_prefixes(
                CACHE_LIST_PREFIX,
                CACHE_ITEM_PREFIX,
                f"list:user:api-keys:{key.user_id}:",
                f"item:user:api-keys:{key.user_id}:",
                "dash:",
            )
        except Exception:
            pass
        # --- End invalidate ---

    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while deleting key from the database.",
        ) from e

    return ResponseApiKey(
        status=200,
        message=f"Key with ID '{id}' deleted successfully.",
        data=id,
    )


@router.post("/assign-role", response_model=ResponseApiKey)
async def assign_role_to_key(
    item: AssignRoleToKeySchema,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_role_assign")),
    ] = None,
) -> ResponseApiKey:
    # Verify key
    key_query = select(table_api_key).where(table_api_key.id == item.api_key_id)
    key_res = await db.execute(key_query)
    key = key_res.scalar_one_or_none()
    if not key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Key with ID '{item.api_key_id}' not found in the system.",
        )

    # Verify role
    role_query = select(table_api_key_role).where(
        table_api_key_role.id == item.api_key_role_id
    )
    role_res = await db.execute(role_query)
    role = role_res.scalar_one_or_none()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{item.api_key_role_id}' not found in the system.",
        )

    # Linking touches both sides: a protected key or a system/protected
    # role is out of reach for a regular administrator.
    ensure_mutable(key, user, action="link")
    ensure_mutable(role, user, action="link")

    # Duplicate check: 400 instead of 500 when role already linked
    existing_link = (
        await db.execute(
            select(api_key_roles_assoc).where(
                and_(
                    api_key_roles_assoc.c.api_key_id == key.id,
                    api_key_roles_assoc.c.role_id == role.id,
                )
            )
        )
    ).scalar_one_or_none()
    if existing_link:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This role is already linked to this key.",
        )
    try:
        await db.execute(
            insert(api_key_roles_assoc).values(api_key_id=key.id, role_id=role.id)
        )
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.API_KEY_ROLE_ASSIGNED.value,
            target_resource="api_keys",
            target_id=key.id,
            changes={
                "new": {
                    "role_id": role.id,
                    "role_name": role.role_name,
                    "api_key_id": key.id,
                }
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred during linking process.",
        ) from e
    # --- Invalidate the API keys cache (list + details): the linked roles
    #     are embedded in the cached list/detail responses ---
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            CACHE_LIST_PREFIX,
            CACHE_ITEM_PREFIX,
            f"list:user:api-keys:{key.user_id}:",
            f"item:user:api-keys:{key.user_id}:",
            "dash:",
        )
    except Exception:
        pass
    # --- End invalidate ---
    return ResponseApiKey(
        status=200,
        message="Role linked to key successfully.",
        data=role.id,
    )


@router.delete("/{api_key_id}/role/{role_id}", response_model=ResponseApiKey)
async def unassign_role_from_key(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    api_key_id: Annotated[int, Path(gt=0)],
    role_id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="api_key_role_delete")),
    ] = None,
) -> ResponseApiKey:
    # Verify key
    key_query = select(table_api_key).where(table_api_key.id == api_key_id)
    key_res = await db.execute(key_query)
    key = key_res.scalar_one_or_none()
    if not key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Key with ID '{api_key_id}' not found in the system.",
        )

    # Verify role
    role_query = select(table_api_key_role).where(
        table_api_key_role.id == role_id
    )
    role_res = await db.execute(role_query)
    role = role_res.scalar_one_or_none()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{role_id}' not found in the system.",
        )

    # Unlinking touches both sides: a protected key or a system/protected
    # role is out of reach for a regular administrator.
    ensure_mutable(key, user, action="unlink")
    ensure_mutable(role, user, action="unlink")

    # The link must exist before it can be removed: answer 404 otherwise
    # instead of failing on a missing row.
    existing_link = (
        await db.execute(
            select(api_key_roles_assoc).where(
                and_(
                    api_key_roles_assoc.c.api_key_id == key.id,
                    api_key_roles_assoc.c.role_id == role.id,
                )
            )
        )
    ).scalar_one_or_none()
    if not existing_link:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This role is not linked to this key.",
        )

    try:
        rem = delete(api_key_roles_assoc).where(
            and_(
                api_key_roles_assoc.c.api_key_id == key.id,
                api_key_roles_assoc.c.role_id == role.id,
            )
        )
        await db.execute(rem)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.API_KEY_ROLE_UNASSIGNED.value,
            target_resource="api_keys",
            target_id=key.id,
            changes={
                "old": {
                    "role_id": role.id,
                    "role_name": role.role_name,
                    "api_key_id": key.id,
                }
            },
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred during unlinking process.",
        ) from e

    # --- Invalidate the API keys cache (list + details): the linked roles
    #     are embedded in the cached list/detail responses ---
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            CACHE_LIST_PREFIX,
            CACHE_ITEM_PREFIX,
            f"list:user:api-keys:{key.user_id}:",
            f"item:user:api-keys:{key.user_id}:",
            "dash:",
        )
    except Exception:
        pass
    # --- End invalidate ---

    return ResponseApiKey(
        status=200,
        message="Role unlinked from key successfully.",
        data=role.id,
    )