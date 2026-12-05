from fastapi import APIRouter, Depends, HTTPException, status, Query, Path
from pydantic import (
    BaseModel,
    field_validator,
    ValidationInfo,
    Field,
    ConfigDict,
)
import html
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from models.<model_name> import <ModelClass> as table_<model_name>
from db.postgres import get_db
from typing import Annotated
import math

router = APIRouter()


class <ModelClass>(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    <field_1>: str = Field(min_length=<min>, max_length=<max>, examples=["<example_1>"])
    <field_2>: str = Field(min_length=<min>, max_length=<max>, examples=["<example_2>"])
    <unique_code_field>: str = Field(
        min_length=<min>,
        max_length=<max>,
        pattern="<regex_pattern>",
        examples=["<example_code>"],
    )


class Add<ModelClass>(BaseModel):
    <field_1>: str = Field(min_length=<min>, max_length=<max>, examples=["<example_1>"])
    <field_2>: str = Field(min_length=<min>, max_length=<max>, examples=["<example_2>"])
    <unique_code_field>: str = Field(
        min_length=<min>,
        max_length=<max>,
        pattern="<regex_pattern>",
        examples=["<example_code>"],
    )

    @field_validator("*", mode="before")
    @classmethod
    def escape_text_fields(cls, value: str, info: ValidationInfo) -> str:
        if isinstance(value, str):
            # Convert special characters like < > & " ' to safe HTML Entities
            return html.escape(value.strip())
        return value


class Pagination<ModelClass>(BaseModel):
    total_count: int
    page: int
    limit: int
    total_pages: int
    items: list[<ModelClass>] = []


class Response<ModelClass>(BaseModel):
    status: int
    message: str
    data: <ModelClass> | Pagination<ModelClass> | int | None = None


@router.get("/{id}", response_model=Response<ModelClass>)
async def get_by_id(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(ge=0)],
) -> Response<ModelClass>:
    query = select(table_<model_name>).where(table_<model_name>.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    return Response<ModelClass>(status=200, message="success", data=data)


@router.get("/code/{code}", response_model=Response<ModelClass>)
async def get_by_code(
    db: Annotated[AsyncSession, Depends(get_db)],
    code: Annotated[
        str, Path(min_length=<min>, max_length=<max>, pattern="<regex_pattern>")
    ],
) -> Response<ModelClass>:
    query = select(table_<model_name>).where(table_<model_name>.<unique_code_field> == code)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item  '{code}' not found in the system.",
        )
    return Response<ModelClass>(status=200, message="success", data=data)


@router.get("/", response_model=Response<ModelClass>)
async def get(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="page number")] = 1,
) -> Response<ModelClass>:
    limit = 10
    offset = (page - 1) * limit
    count_query = select(func.count()).select_from(table_<model_name>)
    total_count_result = await db.execute(count_query)
    total_count = total_count_result.scalar_one()

    total_pages = math.ceil(total_count / limit)
    data_query = select(table_<model_name>).limit(limit).offset(offset)
    data_result = await db.execute(data_query)
    data = data_result.scalars().all()
    return Response<ModelClass>(
        status=200,
        message="success",
        data=Pagination<ModelClass>(
            limit=limit,
            items=data,
            total_count=total_count,
            total_pages=total_pages,
            page=page,
        ),
    )


@router.post("/", response_model=Response<ModelClass>)
async def add(
    item: Add<ModelClass>, db: Annotated[AsyncSession, Depends(get_db)]
) -> Response<ModelClass>:

    query = select(table_<model_name>).where(
        table_<model_name>.<unique_code_field> == item.<unique_code_field>
    )
    result = await db.execute(query)
    existing_data = result.scalar_one_or_none()
    if existing_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Code '{item.<unique_code_field>}' already registered in the system.",
        )
    try:
        new_data = table_<model_name>(
            <field_1>=item.<field_1>,
            <field_2>=item.<field_2>,
            <unique_code_field>=item.<unique_code_field>,
        )
        db.add(new_data)
        await db.commit()
        await db.refresh(new_data)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while saving data to the database.",
        ) from e
    return Response<ModelClass>(
        data=new_data,
        status=200,
        message="Item added successfully.",
    )


@router.delete("/{id}", response_model=Response<ModelClass>)
async def remove(
    db: Annotated[AsyncSession, Depends(get_db)],
    id: Annotated[int, Path(ge=0)],
) -> Response<ModelClass>:
    query = select(table_<model_name>).where(table_<model_name>.id == id)
    result = await db.execute(query)
    data = result.scalar_one_or_none()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Item with ID '{id}' not found in the system.",
        )
    try:
        await db.delete(data)
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unexpected error occurred during deletion process.",
        ) from e
    return Response<ModelClass>(
        status=200,
        message=f"Item with ID '{id}' deleted successfully.",
        data=data.id,
    )
