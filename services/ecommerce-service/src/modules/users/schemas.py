from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from src.core.pagination import PageParams
from src.core.schemas import AdminPassword, Email, Name, Phone, RequestModel

Role = Literal["user", "admin"]


class UserOut(BaseModel):
    id: UUID
    email: str
    full_name: str
    phone: str | None
    role: Role
    created_at: datetime


class AdminUserOut(UserOut):
    is_active: bool
    updated_at: datetime


class ProfileUpdate(RequestModel):
    """Fields that are left out stay as they are. Send `phone: null` to remove the number."""

    full_name: Name | None = None
    phone: Phone | None = None


class PasswordChange(RequestModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: AdminPassword = Field(description="At least 12 characters, or 8 for an admin")


class UserFilters(PageParams):
    email: Email | None = None
    role: Role | None = None
    is_active: bool | None = None


class AdminUserUpdate(RequestModel):
    """Fields that are left out stay as they are."""

    role: Role | None = None
    is_active: bool | None = None
