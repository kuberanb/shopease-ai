"""Errors that services raise, and the handler that gives every error the same format."""

import logging
from typing import Any

import asyncpg
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from src.core.responses import FieldError, InvalidFields, error_response

logger = logging.getLogger(__name__)

INVALID_INPUT = "Please check the submitted data"

# The name of the unique index tells what was already taken.
DUPLICATES = {
    "idx_users_email_unique": "This email is already registered",
    "idx_categories_slug_unique": "A category with this slug already exists",
    "idx_products_slug_unique": "A product with this slug already exists",
    "idx_products_sku_unique": "A product with this SKU already exists",
}


class AppError(Exception):
    """Base of the errors below. The message is shown to the user."""

    status_code: int

    def __init__(
        self, message: str, data: Any = None, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(message)
        self.message = message
        self.data = data
        self.headers = headers


class UnauthorizedError(AppError):
    status_code = 401

    def __init__(self, message: str = "Please log in again") -> None:
        super().__init__(message, headers={"WWW-Authenticate": "Bearer"})


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class TooLargeError(AppError):
    status_code = 413


class UnsupportedImageError(AppError):
    status_code = 415


class InvalidInputError(AppError):
    """A field that only a service can check, reported like any other invalid field."""

    status_code = 422

    def __init__(self, field: str, message: str) -> None:
        errors = InvalidFields(errors=[FieldError(field=field, message=message)])
        super().__init__(INVALID_INPUT, data=errors)


class TooManyRequestsError(AppError):
    status_code = 429

    def __init__(self, retry_after: int) -> None:
        super().__init__(
            "Too many requests. Please try again later.", headers={"Retry-After": str(retry_after)}
        )


class ServiceUnavailableError(AppError):
    status_code = 503

    def __init__(self, data: Any = None) -> None:
        super().__init__("The service is busy or unavailable. Please try again in a moment.", data)


async def handle_error(_: Request, exc: Exception) -> JSONResponse:
    match exc:
        case AppError():
            return error_response(exc.status_code, exc.message, exc.data, exc.headers)
        case HTTPException():  # unknown URLs, wrong methods and oversized bodies
            return error_response(exc.status_code, str(exc.detail), headers=exc.headers)
        case RequestValidationError():
            return error_response(422, INVALID_INPUT, _invalid_fields(exc))
        case asyncpg.UniqueViolationError():
            return error_response(409, DUPLICATES.get(exc.constraint_name, "This already exists"))
        case asyncpg.DataError():  # passed our checks, such as text with a NUL character
            logger.warning("PostgreSQL refused a value: %s", type(exc).__name__)
            return error_response(422, INVALID_INPUT)
    raise exc  # any other database error is a crash


def _invalid_fields(exc: RequestValidationError) -> InvalidFields:
    """Name the field and the problem, but never repeat the value. It may be a password."""
    errors = []
    for error in exc.errors():
        # `loc` starts with where the value came from, such as ("body", "email").
        path = [] if error["type"] == "json_invalid" else error["loc"][1:]
        field = ".".join(str(part) for part in path) or "body"
        errors.append(FieldError(field=field, message=error["msg"]))
    return InvalidFields(errors=errors)


EXCEPTION_HANDLERS = dict.fromkeys(
    (AppError, HTTPException, RequestValidationError, asyncpg.PostgresError), handle_error
)
