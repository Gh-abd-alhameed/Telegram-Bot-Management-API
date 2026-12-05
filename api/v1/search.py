# app/api/v1/search.py
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from core.rate_limit import LIMIT_SEARCH, limiter

router = APIRouter()


class Item(BaseModel):
    id: int
    scope: str
    title: str
    content: str
    department: str
    source: str | None
    source_url_or_path: str
    category: str
    doc_type: str
    year: int
    page: int


@router.get("/", tags=["get data"])
@limiter.limit(LIMIT_SEARCH)
async def get(
    request: Request,
    response: Response,
):
    """Placeholder search root, rate limited to ``LIMIT_SEARCH``."""
    return {"status": 200}


@router.post("/")
@limiter.limit(LIMIT_SEARCH)
async def add_data(
    item: Item,
    request: Request,
    response: Response,
):
    """Placeholder data ingestion, rate limited to ``LIMIT_SEARCH``."""
    pass
