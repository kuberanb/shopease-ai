from typing import Literal
from uuid import UUID

import asyncpg

# Must match documents_status_check in migrations/002_create_documents.sql.
DocumentStatus = Literal[
    "pending",
    "processing",
    "completed",
    "failed",
]


async def create_document(
    conn: asyncpg.Connection,
    *,
    filename: str,
    content_type: str,
    file_size: int,
    storage_key: str,
) -> asyncpg.Record:
    query = """
        INSERT INTO documents (
            filename,
            content_type,
            file_size,
            storage_key,
            status
        )
        VALUES ($1, $2, $3, $4, 'pending')
        RETURNING *
    """

    row = await conn.fetchrow(
        query,
        filename,
        content_type,
        file_size,
        storage_key,
    )

    # fetchrow() is typed Record | None. INSERT ... RETURNING always returns
    # the new row (or raises), so None here would be a bug.
    if row is None:
        raise RuntimeError("INSERT INTO documents returned no row")

    return row


async def get_document(
    conn: asyncpg.Connection,
    document_id: UUID,
) -> asyncpg.Record | None:
    query = """
        SELECT *
        FROM documents
        WHERE id = $1
    """

    return await conn.fetchrow(query, document_id)


async def list_documents(
    conn: asyncpg.Connection,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[asyncpg.Record]:
    query = """
        SELECT *
        FROM documents
        ORDER BY created_at DESC, id DESC
        LIMIT $1 OFFSET $2
    """

    return await conn.fetch(query, limit, offset)


async def update_document_status(
    conn: asyncpg.Connection,
    document_id: UUID,
    *,
    status: DocumentStatus,
    error_message: str | None = None,
) -> asyncpg.Record | None:
    query = """
        UPDATE documents
        SET
            status = $2,
            error_message = $3,
            updated_at = NOW()
        WHERE id = $1
        RETURNING *
    """

    return await conn.fetchrow(
        query,
        document_id,
        status,
        error_message,
    )


async def delete_document(
    conn: asyncpg.Connection,
    document_id: UUID,
) -> bool:
    result = await conn.execute(
        """
        DELETE FROM documents
        WHERE id = $1
        """,
        document_id,
    )

    return result == "DELETE 1"