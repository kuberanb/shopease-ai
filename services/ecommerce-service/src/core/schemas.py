"""The base of every request body, and the field types they share."""

from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints
from pydantic_core import PydanticCustomError

from src.core.security import is_common_password


class RequestModel(BaseModel):
    """Refuses unknown fields, such as `role` when registering."""

    model_config = ConfigDict(extra="forbid")


def _refuse_common_password(password: str) -> str:
    if is_common_password(password):
        raise PydanticCustomError("common_password", "This password is too common")
    return password


Email = Annotated[EmailStr, AfterValidator(str.lower)]
AdminPassword = Annotated[str, Field(min_length=8, max_length=128)]
NewPassword = Annotated[
    str, Field(min_length=12, max_length=128), AfterValidator(_refuse_common_password)
]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Phone = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9][0-9 ()-]{5,18}[0-9]$")
]
Slug = Annotated[str, StringConstraints(max_length=200, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
