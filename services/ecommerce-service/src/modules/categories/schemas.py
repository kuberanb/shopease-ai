from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from src.core.schemas import Name, RequestModel, Slug


class CategoryOut(BaseModel):
    id: UUID
    name: str
    slug: str


class AdminCategoryOut(CategoryOut):
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CategoryCreate(RequestModel):
    name: Name
    slug: Slug
    is_active: bool = True


class CategoryUpdate(RequestModel):
    """Fields that are left out stay as they are."""

    name: Name | None = None
    slug: Slug | None = None
    is_active: bool | None = None
