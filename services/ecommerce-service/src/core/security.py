"""Password hashing, access tokens and refresh tokens."""

import asyncio
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from src.core.config import get_settings
from src.core.exceptions import UnauthorizedError

ALGORITHM = "HS256"
ISSUER = "shopease"
AUDIENCE = "shopease-api"

_COMMON_PASSWORDS = frozenset(
    Path(__file__).with_name("common_passwords.txt").read_text(encoding="utf-8").splitlines()
)

# TODO: temporarily off. Set to True before launch, and first add common passwords of 8 to 11
# characters to the list, which only has longer ones.
CHECK_COMMON_PASSWORDS = False

_hasher = PasswordHash.recommended()
# One check uses about 64 MB, so only a few may run at the same time.
_hash_slots = asyncio.Semaphore(4)
# Checked for an unknown email, so it takes as long as a wrong password.
_dummy_hash = _hasher.hash(secrets.token_hex(16))


def is_common_password(password: str) -> bool:
    return CHECK_COMMON_PASSWORDS and password.lower() in _COMMON_PASSWORDS


async def hash_password(password: str) -> str:
    async with _hash_slots:
        return await asyncio.to_thread(_hasher.hash, password)


async def verify_password(password: str, password_hash: str | None) -> tuple[bool, str | None]:
    """Check a password. The second value is a newer hash to save, if the old one is outdated."""
    async with _hash_slots:
        valid, new_hash = await asyncio.to_thread(
            _hasher.verify_and_update, password, password_hash or _dummy_hash
        )
    return valid and password_hash is not None, new_hash


def create_access_token(user_id: UUID, session_id: UUID) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "sid": str(session_id),
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm=ALGORITHM)


def read_access_token(token: str) -> tuple[UUID, UUID]:
    """Return the user id and session id. Anything but a valid token is a 401."""
    try:
        claims = jwt.decode(
            token,
            get_settings().jwt_secret.get_secret_value(),
            algorithms=[ALGORITHM],
            audience=AUDIENCE,
            issuer=ISSUER,
            options={"require": ["sub", "sid", "iss", "aud", "iat", "exp"]},
        )
        return UUID(claims["sub"]), UUID(claims["sid"])
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise UnauthorizedError from exc


def new_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def sha256(value: str) -> bytes:
    """For refresh tokens, which are random and so need no slow password hash."""
    return hashlib.sha256(value.encode()).digest()
