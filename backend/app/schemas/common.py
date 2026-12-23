"""
NovaRetail — Common Schemas (Pagination & Standard Response Wrappers)
"""

from typing import Any, Optional
from pydantic import BaseModel, Field


class PaginationMeta(BaseModel):
    """Pagination metadata included in list responses."""
    page: int = Field(ge=1, description="Current page number (1-indexed)")
    page_size: int = Field(ge=1, le=100, description="Items per page")
    total: int = Field(ge=0, description="Total number of items")
    total_pages: int = Field(ge=0, description="Total number of pages")


class ApiResponse(BaseModel):
    """Standard API response wrapper."""
    status: str = "success"
    data: Any = None
    message: Optional[str] = None
    code: Optional[str] = None


class PaginatedResponse(BaseModel):
    """Standard paginated list response."""
    status: str = "success"
    data: list[Any] = []
    meta: PaginationMeta
