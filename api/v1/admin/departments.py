from fastapi import APIRouter, Depends, HTTPException, Request, status, Query, Path
from app_logging import logger
from pydantic import BaseModel, field_validator, ValidationInfo, Field, ConfigDict
import html
import json
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from models.reference import Department as table_department, Admin as SQLAlchemyAdmin
from db.postgres import get_db
from typing import Annotated
from services.authorization import require_permission
from services.audit_service import _audit
from core.enums import AuditAction
from services.protection import apply_protection_flag, ensure_mutable
from core.cache import get_cache


router = APIRouter()

# Cache key families for this resource: the list, the single item and the
# code lookup share one invalidation root. Department rows also feed the
# dashboard "bots_by_department" breakdown, so writes invalidate "dash:" too.
CACHE_LIST_PREFIX = "list:admin:departments"
CACHE_ITEM_PREFIX = "item:admin:departments"


class Department(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    # `note` is nullable in the database model, so it must be optional here
    # as well - otherwise listing a department without a note raises a 500.
    note: str | None = None
    name: str
    code: str
    is_protected: bool = False


class AddDepartment(BaseModel):
    name: str = Field(min_length=2, max_length=100, examples=["HR"])
    note: str | None = None
    code: str = Field(
        min_length=2,
        max_length=50,
        pattern="^[a-zA-Z]+(?:_[a-zA-Z]+)*$",
        examples=["branch_hr"],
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


class EditDepartment(BaseModel):
    id: int = Field(gt=0, examples=[1], default=1)
    name: str = Field(min_length=2, max_length=100, examples=["HR"])
    note: str | None = None
    code: str = Field(
        min_length=2,
        max_length=50,
        pattern="^[a-zA-Z]+(?:_[a-zA-Z]+)*$",
        examples=["branch_hr"],
    )
    is_protected: bool | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("code", "name", "note", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            # Convert special characters like < > & " ' to safe HTML Entities
            return html.escape(value.strip())
        return value


class PaginationDepartment(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[Department] = []


class ResponseDepartment(BaseModel):
    status: int
    message: str
    data: Department | list[Department] | PaginationDepartment | int | None = None


@router.get("/", response_model=ResponseDepartment)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="department_view")),
    ] = None,
) -> ResponseDepartment:
    # --- Redis cache lookup (list of departments) ---
    cache_key = CACHE_LIST_PREFIX
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseDepartment.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    data_query = select(table_department)
    data_result = await db.execute(data_query)
    data = data_result.scalars().all()
    response = ResponseDepartment(status=200, message="success", data=data)

    # --- Store in Redis ---
    try:
        cache = await get_cache()
        await cache.set(cache_key, json.dumps(response.model_dump(mode="json")))
    except Exception:
        pass
    # --- End store ---
    return response


@router.get("/{id}", response_model=ResponseDepartment)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="department_view")),
    ] = None,
) -> ResponseDepartment:
    # --- Redis cache lookup (single department) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:{id}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseDepartment.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = select(table_department).where(table_department.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    response = ResponseDepartment(status=200, message="success", data=data)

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


@router.get("/code/{code}", response_model=ResponseDepartment)
async def get_by_code(
    db: Annotated[AsyncSession, Depends(get_db)],
    code: Annotated[
        # Same pattern as AddDepartment/EditDepartment: a code that can be
        # created must also be retrievable.
        str, Path(min_length=2, max_length=50, pattern="^[a-zA-Z]+(?:_[a-zA-Z]+)*$")
    ],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="department_view")),
    ] = None,
) -> ResponseDepartment:
    # --- Redis cache lookup (department by code, normalized) ---
    cache_key = f"{CACHE_ITEM_PREFIX}:code:{code.strip().lower()}"
    try:
        cache = await get_cache()
        cached = await cache.get(cache_key)
        if cached is not None:
            return ResponseDepartment.model_validate(json.loads(cached))
    except Exception:
        pass  # graceful degradation
    # --- End cache lookup ---

    query = select(table_department).where(table_department.code == code)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item  '{code}' not found in the system.",
        )
    response = ResponseDepartment(status=200, message="success", data=data)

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


@router.post("/", response_model=ResponseDepartment)
async def add(
    item: AddDepartment,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="department_create")),
    ] = None,
) -> ResponseDepartment:
    query = select(table_department).where(table_department.code == item.code)
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if existing_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Code '{item.code}' already registered in the system.",
        )
    try:
        new_data = table_department(
            name=item.name,
            code=item.code,
            note=item.note,
            is_protected=item.is_protected,
        )
        db.add(new_data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.DEPARTMENT_CREATED.value,
            target_resource="departments",
            target_id=new_data.id,
            changes={"new": {
                "name": new_data.name,
                "code": new_data.code,
                "note": new_data.note,
            }},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        await db.refresh(new_data)
        # --- Invalidate the departments cache (list + details) + dashboard ---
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
    return ResponseDepartment(
        data=new_data,
        status=200,
        message="Item added successfully.",
    )


@router.put("/", response_model=ResponseDepartment)
async def edit(
    item: EditDepartment, 
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="department_update")),
    ] = None,
) -> ResponseDepartment:
    query = select(table_department).where(table_department.id == item.id)
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if not existing_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"ID '{item.id}' not previously registered in the system.",
        )

    # Protected departments answer to the system account only.
    ensure_mutable(existing_data, user, action="update", incoming=item)

    if existing_data.code != item.code:
        check_if_uniq_query = select(table_department).where(
            table_department.code == item.code
        )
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
    existing_data.note = item.note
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
            action=AuditAction.DEPARTMENT_UPDATED.value,
            target_resource="departments",
            target_id=existing_data.id,
            changes={"old": old_values, "new": new_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        await db.refresh(existing_data)
        # --- Invalidate the departments cache (list + details) + dashboard ---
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
    return ResponseDepartment(
        data=existing_data,
        status=200,
        message="Item updated successfully.",
    )


@router.delete("/{id}", response_model=ResponseDepartment)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    id: Annotated[int, Path(gt=0)],
    user: Annotated[
        SQLAlchemyAdmin,
        Depends(require_permission(permission_code="department_delete")),
    ] = None,
) -> ResponseDepartment:
    query = select(table_department).where(table_department.id == id)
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
        "note": data.note,
    }
    try:
        await db.delete(data)
        await db.flush()
        await _audit(
            db,
            actor_type="admin",
            actor_id=user.id,
            action=AuditAction.DEPARTMENT_DELETED.value,
            target_resource="departments",
            target_id=data.id,
            changes={"old": old_values},
            ip_address=request.client.host,
            user_agent=request.headers.get("user-agent"),
            status_code=200,
        )
        await db.commit()

        # --- Invalidate the departments cache (list + details) + dashboard ---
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
        # The department is still referenced by users or training datasets.
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "This department is still referenced by other records "
                "(users or training datasets) and cannot be deleted."
            ),
        ) from e
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred during deletion process.",
        ) from e
    return ResponseDepartment(
        status=200,
        message=f"Item with ID '{id}' deleted successfully.",
        data=data.id,
    )
