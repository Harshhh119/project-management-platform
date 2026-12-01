"""Shared API response envelopes and pagination schemas."""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """Consistent success response wrapper."""

    success: bool = True
    message: str = "OK"
    data: T | None = None


class PaginationMeta(BaseModel):
    """Pagination metadata for list endpoints."""

    total: int
    page: int
    page_size: int
    total_pages: int


class PaginatedResponse(BaseModel, Generic[T]):
    """Consistent paginated response wrapper."""

    success: bool = True
    message: str = "OK"
    data: list[T]
    meta: PaginationMeta
