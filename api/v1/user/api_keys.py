"""The API keys of the end user.

A user manages their own keys: they may list them, create one, delete one
and link an API-key role to one of them. The owner of a key is the
authenticated account, so the body of a creation carries no ``user_id`` - a
client must not be able to name a server-managed value.

The raw key is shown once, in the answer of the creation. Only its digest
is stored.
"""

import math
import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, status
from sqlalchemy import and_, delete, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from api.v1.schemas.api_keys import (
    AddOwnApiKey,
    ApiKey,
    ApiKeyRoleResponse,
    AssignRoleToKeySchema,
    CreatedApiKey,
    PaginationApiKeys,
    ResponseApiKey,
)
from db.postgres import get_db
from helper.utils import hash_api_key
from models.reference import (
    ApiKey as table_api_key,
    ApiKeyRole as table_api_key_role,
    api_key_roles_assoc,
)
from services.api_key_service import resolve_expires_at
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import ensure_mutable
from services.unified_authorization import require_unified_permission
from core.cache import get_cache
import json


router = APIRouter()

# Cache key families for this resource. Every key carries the owner's id:
# this panel serves one user's keys only, so the user_id isolates the
# cached responses between accounts. The admin families embed the same
# keys, so the write paths invalidate both sides.
CACHE_LIST_PREFIX = "list:user:api-keys"
CACHE_ITEM_PREFIX = "item:user:api-keys"
CACHE_ADMIN_LIST_PREFIX = "list:admin:api-keys"
CACHE_ADMIN_ITEM_PREFIX = "item:admin:api-keys"


async def _invalidate_key_caches(user_id: int) -> None:
    """Invalidate the user's key caches, the admin keys cache and the
    dashboard aggregates (approved rule: every write invalidates its
    families plus ``dash:``)."""
    try:
        cache = await get_cache()
        await cache.invalidate_prefixes(
            f"{CACHE_LIST_PREFIX}:{user_id}:",
            f"{CACHE_ITEM_PREFIX}:{user_id}:",
            CACHE_ADMIN_LIST_PREFIX,
            CACHE_ADMIN_ITEM_PREFIX,
            "dash:",
        )
    except Exception:
        pass  # graceful degradation


def _key_query(user_id: int):
    """The query that loads the keys of one user."""
    return (
        select(table_api_key)
        .options(
            joinedload(table_api_key.user),
            selectinload(table_api_key.roles),
        )
        .where(table_api_key.user_id == user_id)
    )


async def _own_key(db: AsyncSession, user_id: int, key_id: int):
    """Return one of the keys of the user, or answer 404."""
    result = await db.execute(
        _key_query(user_id).where(table_api_key.id == key_id)
    )
    api_key = result.unique().scalar_one_or_none()
    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Key with ID '{key_id}' not found in the system.",
        )
    return api_key


@router.get("/", response_model=ResponseApiKey)
async def get_keys(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="api_key_view")),
    ] = None,
) -> ResponseApiKey:
    """List the API keys of the authenticated account."""
    limit = 10

    # --- Redis cache lookup (this user's paginated keys) ---
    cache_key = f"{CACHE_LIST_PREFIX}:{current_user.id}:{page}:{limit}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseApiKey.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    offset = (page - 1) * limit

    count_query = select(func.count()).select_from(table_api_key).where(
        table_api_key.user_id == current_user.id
    )
    total_count = (await db.execute(count_query)).scalar_one()
    total_pages = math.ceil(total_count / limit)

    result = await db.execute(
        _key_query(current_user.id).limit(limit).offset(offset)
    )
    data = result.unique().scalars().all()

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
async def get_key_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="api_key_view")),
    ] = None,
) -> ResponseApiKey:
    """Return one of the API keys of the authenticated account."""
    # --- Redis cache lookup (single key of this user) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{current_user.id}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseApiKey.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    data = await _own_key(db, current_user.id, id)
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
    item: AddOwnApiKey,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="api_key_create")),
    ] = None,
) -> ResponseApiKey:
    """Create an API key for the authenticated account.

    The owner is the authenticated account, and the key stops working when
    the chosen lifetime is over.
    """
    try:
        # 1. Generate a cryptographically secure random raw key (43 chars) -
        #    it cannot be guessed or predicted.
        raw_key = secrets.token_urlsafe(32)

        # 2. Store the SHA-256 digest of the raw key - the original key is
        #    never stored in the database.
        new_key = table_api_key(
            user_id=current_user.id,
            name=item.name,
            key_hash=hash_api_key(raw_key),
            expires_at=resolve_expires_at(item.expiry),
        )
        db.add(new_key)
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=current_user.id,
            action=AuditAction.API_KEY_CREATED.value,
            target_resource="api_keys",
            target_id=new_key.id,
            # The raw key and its digest are secrets and are never logged.
            changes={"new": {
                "name": new_key.name,
                "expires_at": str(new_key.expires_at) if new_key.expires_at else None,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=201,
        )
        await db.commit()
        await db.refresh(new_key)

        # --- Invalidate the key caches (this user + admin) + dashboard ---
        await _invalidate_key_caches(current_user.id)
        # --- End invalidate ---

        # 3. Return the raw key only once in the response. After this moment
        #    it cannot be retrieved - the client must save it immediately.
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
        message=(
            "Key created successfully. ⚠️ Key is displayed only once - "
            "save it now!"
        ),
        data=created,
    )


@router.delete("/{id}", response_model=ResponseApiKey)
async def delete_key(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="api_key_delete")),
    ] = None,
) -> ResponseApiKey:
    """Delete one of the API keys of the authenticated account."""
    key = await _own_key(db, current_user.id, id)

    # A protected key answers to the system account only, even to its
    # owner.
    ensure_mutable(key, current_user, action="delete")

    try:
        await db.delete(key)
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=current_user.id,
            action=AuditAction.API_KEY_DELETED.value,
            target_resource="api_keys",
            target_id=key.id,
            changes={"old": {
                "name": key.name,
                "user_id": key.user_id,
                "expires_at": str(key.expires_at) if key.expires_at else None,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the key caches (this user + admin) + dashboard ---
        await _invalidate_key_caches(current_user.id)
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
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="api_key_role_assign")),
    ] = None,
) -> ResponseApiKey:
    """Link an API-key role to one of the keys of the account."""
    key = await _own_key(db, current_user.id, item.api_key_id)

    role = (
        await db.execute(
            select(table_api_key_role).where(
                table_api_key_role.id == item.api_key_role_id
            )
        )
    ).scalar_one_or_none()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{item.api_key_role_id}' not found in the system.",
        )

    # Linking touches both sides: a protected key or a system/protected
    # role is out of reach for an end user.
    ensure_mutable(key, current_user, action="link")
    ensure_mutable(role, current_user, action="link")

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
            insert(api_key_roles_assoc).values(
                api_key_id=key.id, role_id=role.id
            )
        )
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=current_user.id,
            action=AuditAction.API_KEY_ROLE_ASSIGNED.value,
            target_resource="api_keys",
            target_id=key.id,
            changes={"new": {
                "role_id": role.id,
                "role_name": role.role_name,
                "api_key_id": key.id,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the key caches (this user + admin) + dashboard ---
        await _invalidate_key_caches(current_user.id)
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred during linking process.",
        ) from e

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
    current_user: Annotated[
        object,
        Depends(require_unified_permission(permission_code="api_key_role_delete")),
    ] = None,
) -> ResponseApiKey:
    """Unlink an API-key role from one of the keys of the account."""
    key = await _own_key(db, current_user.id, api_key_id)

    role = (
        await db.execute(
            select(table_api_key_role).where(
                table_api_key_role.id == role_id
            )
        )
    ).scalar_one_or_none()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role with ID '{role_id}' not found in the system.",
        )

    # Linking/unlinking touches both sides: a protected key or a system/protected
    # role is out of reach for an end user.
    ensure_mutable(key, current_user, action="unlink")
    ensure_mutable(role, current_user, action="unlink")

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
        result = await db.execute(rem)
        await db.flush()
        await _audit(
            db,
            actor_type="user",
            actor_id=current_user.id,
            action=AuditAction.API_KEY_ROLE_UNASSIGNED.value,
            target_resource="api_keys",
            target_id=key.id,
            changes={"old": {
                "role_id": role.id,
                "role_name": role.role_name,
                "api_key_id": key.id,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the key caches (this user + admin) + dashboard ---
        await _invalidate_key_caches(current_user.id)
        # --- End invalidate ---
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred during unlinking process.",
        ) from e

    return ResponseApiKey(
        status=200,
        message="Role unlinked from key successfully.",
        data=role.id,
    )
