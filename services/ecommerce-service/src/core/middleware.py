"""Code that runs around every request."""

import logging
from time import perf_counter
from uuid import uuid4

from fastapi import HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.core.config import Settings, get_settings
from src.core.logging import request_id
from src.core.responses import error_response

logger = logging.getLogger(__name__)


async def handle_request(request: Request, call_next: RequestResponseEndpoint) -> Response:
    """Turn a crash into a general 500, add the security headers, and log one line."""
    started_at = perf_counter()
    new_id = uuid4().hex
    request_id.set(new_id)
    path = request.url.path

    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unexpected error")
        response = error_response(500, "Something went wrong. Please try again later.")

    response.headers["X-Request-ID"] = new_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if get_settings().is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"

    duration = (perf_counter() - started_at) * 1000
    logger.info("%s %s %s %.0fms", request.method, path, response.status_code, duration)
    return response


class LimitBodySize:
    """Count the bytes of the body while it arrives, and stop when there are too many."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        settings = get_settings()
        limit = settings.body_max_bytes
        if scope.get("path", "").endswith("/images"):
            limit = settings.image_max_bytes + 64 * 1024  # the form around the file
        received = 0

        async def receive_limited() -> Message:
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > limit:
                # FastAPI turns any other exception raised here into a 400.
                raise HTTPException(413, "The request is too large")
            return message

        await self.app(scope, receive_limited, send)


def build_middleware(settings: Settings) -> list[Middleware]:
    return [
        # First, so a browser on another origin can read every response, even a 500.
        Middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
            expose_headers=["X-Request-ID", "Retry-After"],
        ),
        Middleware(BaseHTTPMiddleware, dispatch=handle_request),
        Middleware(LimitBodySize),
    ]
