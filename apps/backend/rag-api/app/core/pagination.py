"""Offset pagination shared by list endpoints.

Usage in a router::

    async def list_things(pagination: Pagination, ...) -> Page[ThingRead]:
        items, total = await service.list(limit=pagination.limit, offset=pagination.offset)
        return Page.build(items, total, pagination)
"""

from dataclasses import dataclass
from typing import Annotated, Generic, TypeVar

from fastapi import Depends, Query
from pydantic import BaseModel

T = TypeVar("T")

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


@dataclass(frozen=True, slots=True)
class PaginationParams:
    page: int
    page_size: int

    @property
    def limit(self) -> int:
        return self.page_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


def get_pagination(
    page: Annotated[int, Query(ge=1, description="Page number, starting at 1")] = 1,
    page_size: Annotated[
        int, Query(ge=1, le=MAX_PAGE_SIZE, description="Items per page")
    ] = DEFAULT_PAGE_SIZE,
) -> PaginationParams:
    return PaginationParams(page=page, page_size=page_size)


Pagination = Annotated[PaginationParams, Depends(get_pagination)]


class Page(BaseModel, Generic[T]):
    """A page of results. A page beyond the last one is valid and has no items."""

    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int

    @classmethod
    def build(cls, items: list[T], total: int, pagination: PaginationParams) -> "Page[T]":
        return cls(
            items=items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            # Ceiling division; an empty list still has one (empty) page
            pages=max(1, -(-total // pagination.page_size)),
        )
