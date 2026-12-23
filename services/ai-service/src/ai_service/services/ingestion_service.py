

import asyncio
from pathlib import Path
from uuid import UUID

import asyncpg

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

async def upload_and_ingest_document(
    conn: asyncpg.Connection,
    *,
    filename: str,
    content_type: str,
    file_size: int,
    storage_key: str,
    file_path: str | Path,
    content_hash: str,
    doc_type: str | None = None,
) -> asyncpg.Record:
    """Register and process an uploaded document."""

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

    # 2. Process the registered document.
    return await ingest_document(
        conn,
        document_id=document["id"],
        file_path=file_path,
    )