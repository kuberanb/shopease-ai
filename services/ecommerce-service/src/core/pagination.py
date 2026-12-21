"""Lists are always returned one page at a time."""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field


class PageParams(BaseModel):
    """Query parameters of every list. Lists with filters add their own fields."""

    model_config = ConfigDict(extra="forbid")

    page: int = Field(1, ge=1, le=100_000)
    page_size: int = Field(20, ge=1, le=100)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class Page[T](BaseModel):
    items: list[T]
    page: int
    page_size: int
    total: int

    @classmethod
    def of(cls, items: list[T], total: int, params: PageParams) -> Self:
        return cls(items=items, page=params.page, page_size=params.page_size, total=total)
