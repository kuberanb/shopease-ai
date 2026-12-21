"""The one response format that every endpoint uses, for success and for errors."""

from collections.abc import Mapping
from typing import Any

from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ApiResponse[T](BaseModel):
    status: bool = True
    message: str
    data: T | None = None
    error: bool = False


class FieldError(BaseModel):
    field: str
    message: str


class InvalidFields(BaseModel):
    """The `data` of a 422 response."""

    errors: list[FieldError]


def error_response(
    status_code: int,
    message: str,
    data: Any = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = ApiResponse[Any](status=False, message=message, data=data, error=True)
    return JSONResponse(body.model_dump(mode="json"), status_code=status_code, headers=headers)
