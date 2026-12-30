

import asyncio
from pathlib import Path
from uuid import UUID

import asyncpg

from ai_service.core.celery_app import celery_app
from ai_service.core.config import get_settings
from ai_service.core.db import open_pool
from ai_service.rag.embeddings.embeddings import generate_embeddings
from ai_service.rag.ingestion.pipeline import process_document
from ai_service.repositories import (
    document_chunk_repository,
    document_repository,
)


async def register_document(
    conn: asyncpg.Connection,
    *,
    filename: str,
    content_type: str,
    file_size: int,
    storage_key: str,
    content_hash: str,
    doc_type: str | None = None,
) -> asyncpg.Record:
    """Register an uploaded document in the database."""

    return await document_repository.create_document(
        conn,
        filename=filename,
        content_type=content_type,
        file_size=file_size,
        storage_key=storage_key,
        content_hash=content_hash,
        doc_type=doc_type,
    )


async def ingest_document(
    conn: asyncpg.Connection,
    document_id: UUID,
    file_path: str | Path,
) -> asyncpg.Record:
    """Process a document and store its chunks and embeddings."""

    document = await document_repository.update_document_status(
        conn,
        document_id,
        status="processing",
    )

    if document is None:
        raise ValueError(f"Document not found: {document_id}")

    try:
        # 1. Load document and split it into chunks.
        chunks = await asyncio.to_thread(
            process_document,
            file_path,
        )

        if not chunks:
            raise ValueError("Document contains no usable content.")

        # 2. Tag every chunk, so retrieval can filter on these keys. The
        #    loader set source to the stored name (a UUID); use the real one.
        for chunk in chunks:
            chunk.metadata["source"] = document["filename"]

            if document["doc_type"]:
                chunk.metadata["doc_type"] = document["doc_type"]

        # 3. Generate embeddings for all chunks.
        embeddings = await asyncio.to_thread(
            generate_embeddings,
            chunks,
        )

        # 4. Save chunks and mark document as completed.
        async with conn.transaction():
            await document_chunk_repository.insert_document_chunks(
                conn,
                document_id,
                chunks,
                embeddings,
            )

            updated_document = (
                await document_repository.update_document_status(
                    conn,
                    document_id,
                    status="completed",
                )
            )

        if updated_document is None:
            raise ValueError(
                f"Document disappeared during ingestion: {document_id}"
            )

        return updated_document

    except Exception as exc:
        await document_repository.update_document_status(
            conn,
            document_id,
            status="failed",
            error_message=str(exc)[:1000],
        )

        raise


@celery_app.task
def ingest_document_task(document_id: str, storage_key: str) -> None:
    """Runs in the Celery worker, which knows no async."""

    async def run() -> None:
        async with open_pool() as pool, pool.acquire() as conn:
            await ingest_document(
                conn,
                UUID(document_id),
                get_settings().storage_dir / storage_key,
            )

    asyncio.run(run())


async def upload_and_queue_document(
    conn: asyncpg.Connection,
    *,
    filename: str,
    content_type: str,
    file_size: int,
    storage_key: str,
    content_hash: str,
    doc_type: str | None = None,
) -> asyncpg.Record:
    """Register an uploaded document, and let the worker process it."""

    # 1. Register document in PostgreSQL.
    document = await register_document(
        conn,
        filename=filename,
        content_type=content_type,
        file_size=file_size,
        storage_key=storage_key,
        content_hash=content_hash,
        doc_type=doc_type,
    )

    # 2. Queue it. Without a queue it would stay pending, so mark it as failed:
    #    then the same file can be uploaded again.
    try:
        await asyncio.to_thread(
            ingest_document_task.delay, str(document["id"]), storage_key
        )
    except Exception:
        await document_repository.update_document_status(
            conn,
            document["id"],
            status="failed",
            error_message="The queue is not reachable.",
        )
        raise

    return document