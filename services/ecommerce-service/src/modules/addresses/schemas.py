from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from src.core.schemas import Name, Phone, RequestModel

PostalCode = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9][A-Za-z0-9 -]{1,11}$")
]
Country = Annotated[str, StringConstraints(to_upper=True, pattern=r"^[A-Za-z]{2}$")]


class Address(BaseModel):
    """Where to deliver. Each order keeps its own copy of these fields."""

    full_name: str
    phone: str
    line1: str
    line2: str | None
    city: str
    state: str
    postal_code: str
    country: str


class AddressOut(Address):
    id: UUID
    is_default: bool
    created_at: datetime
    updated_at: datetime


class AddressCreate(RequestModel):
    """`country` is a two-letter code such as IN. The first address becomes the default."""

    full_name: Name
    phone: Phone
    line1: Name
    line2: Name | None = None
    city: Name
    state: Name
    postal_code: PostalCode
    country: Country
    is_default: bool = False


class AddressUpdate(RequestModel):
    """Fields that are left out stay as they are. Send `line2: null` to remove that line."""

    full_name: Name | None = None
    phone: Phone | None = None
    line1: Name | None = None
    line2: Name | None = None
    city: Name | None = None
    state: Name | None = None
    postal_code: PostalCode | None = None
    country: Country | None = None
    is_default: bool | None = None
