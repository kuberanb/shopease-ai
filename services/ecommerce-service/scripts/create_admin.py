"""Create an admin. The API cannot do this, because registering always makes a normal user.

Run it with: uv run python -m scripts.create_admin
"""

import asyncio
import logging
import sys
from getpass import getpass

import asyncpg
from pydantic import ValidationError

from src.core.config import get_settings
from src.core.security import hash_password
from src.modules.auth.schemas import NewAdmin
from src.modules.users import repository

logger = logging.getLogger(__name__)


async def create_admin(body: NewAdmin) -> None:
    password_hash = await hash_password(body.password)
    conn = await asyncpg.connect(get_settings().database_url.get_secret_value())
    try:
        await repository.create(
            conn, body.email, password_hash, body.full_name, body.phone, role="admin"
        )
    finally:
        await conn.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    email = input("Email: ")
    full_name = input("Full name: ")
    password = getpass("Password, at least 8 characters (it stays hidden): ")
    if getpass("The same password again: ") != password:
        sys.exit("The two passwords are different.")
    try:
        body = NewAdmin(email=email, full_name=full_name, password=password)
        asyncio.run(create_admin(body))
    except ValidationError as exc:
        sys.exit("\n".join(f"{error['loc'][0]}: {error['msg']}" for error in exc.errors()))
    except asyncpg.UniqueViolationError:
        sys.exit("This email is already registered.")
    logger.info("Admin created. You can log in now.")


if __name__ == "__main__":
    main()
