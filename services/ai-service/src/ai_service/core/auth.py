"""Who is calling? ecommerce-service owns the logins, so it checks the token."""

import logging
from typing import Annotated, Literal
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Reads "Authorization: Bearer <token>" from the request.
# auto_error=False: we send our own 401 when the token is missing.
bearer = HTTPBearer(auto_error=False, description="The access token from /auth/login")
BearerToken = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


class LoggedInUser(BaseModel):
    id: UUID
    role: Literal["user", "admin"]


def _please_log_in() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Please log in.",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(request: Request, token: BearerToken) -> LoggedInUser:
    """Authentication: ask ecommerce-service whose token this is."""

    # A real token is plain ASCII. httpx can't send anything else in a header.
    if token is None or not token.credentials.isascii():
        raise _please_log_in()

    client: httpx.AsyncClient = request.app.state.ecommerce_http

    try:
        response = await client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token.credentials}"},
        )

        # The token is fake or expired, or the user logged out.
        if response.status_code == status.HTTP_401_UNAUTHORIZED:
            raise _please_log_in()

        response.raise_for_status()
        return LoggedInUser.model_validate(response.json()["data"])

    # ecommerce-service is down or gave a strange answer. We don't know who
    # this is, so nobody gets in. 503, not 401: the login may still be fine.
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        logger.warning("Could not check a login: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cannot check your login right now. Please try again.",
        ) from exc


CurrentUser = Annotated[LoggedInUser, Depends(get_current_user)]


async def require_customer(user: CurrentUser) -> LoggedInUser:
    """Authorization: only customers."""

    if user.role != "user":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only customers can use the chat.",
        )
    return user


async def require_admin(user: CurrentUser) -> LoggedInUser:
    """Authorization: only admins."""

    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an admin can do this.",
        )
    return user


CurrentCustomer = Annotated[LoggedInUser, Depends(require_customer)]
