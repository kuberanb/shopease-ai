
import hashlib
import logging
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)

from ai_service.core.config import get_settings
from ai_service.core.db import Connection
from ai_service.core.dependencies import get_db
from ai_service.core.rate_limit import limit_per_minute
from ai_service.repositories import document_repository
from ai_service.schemas.document import (
    DocType,
    DocumentListResponse,
    DocumentResponse,
)
from ai_service.services.ingestion_service import (
    upload_and_queue_document,
)

logger = logging.getLogger(__name__)

# A database connection for the request. Annotated keeps the type (Connection)
# and the FastAPI instruction (Depends) together, instead of hiding Depends(...)
# in a default value, which ruff reports as B008.
DbConnection = Annotated[Connection, Depends(get_db)]

router = APIRouter(prefix="/documents", tags=["Documents"])

settings = get_settings()

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv",
}

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


@router.post(
    "/upload",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[limit_per_minute("upload")],
)
async def upload_document(
    file: Annotated[UploadFile, File()],
    conn: DbConnection,
    doc_type: Annotated[DocType | None, Form()] = None,
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    extension = Path(file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format.",
        )

    storage_dir = settings.storage_dir
    storage_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid4().hex}{extension}"
    file_path = storage_dir / stored_filename

    file_size = 0
    # SHA-256 of the file's bytes, built up while it is saved. The same file
    # gives the same hash, whatever its filename.
    hasher = hashlib.sha256()

    try:
        with file_path.open("wb") as destination:
            while content := await file.read(1024 * 1024):
                file_size += len(content)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File exceeds the 20 MB limit.",
                    )

                destination.write(content)
                hasher.update(content)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        content_hash = hasher.hexdigest()

        existing = await document_repository.get_document_by_content_hash(
            conn,
            content_hash,
        )

        if existing is not None:
            raise HTTPException(
                status_code=409,
                detail=f"This file was already uploaded as document {existing['id']}.",
            )

        document = await upload_and_queue_document(
            conn,
            filename=file.filename,
            content_type=file.content_type or "application/octet-stream",
            file_size=file_size,
            storage_key=stored_filename,
            content_hash=content_hash,
            doc_type=doc_type,
        )

        return {
            "id": str(document["id"]),
            "filename": document["filename"],
            "doc_type": document["doc_type"],
            "status": document["status"],
            "message": "Document uploaded. It is processed in the background.",
        }

    except HTTPException:
        file_path.unlink(missing_ok=True)
        raise

    except Exception as exc:
        logger.exception("Could not queue %s", stored_filename)
        # Keep the file, because its document is still listed, as failed.
        raise HTTPException(
            status_code=500,
            detail="The document could not be queued. Please try again later.",
        ) from exc

    finally:
        await file.close()


@router.get("", response_model=DocumentListResponse)
async def get_documents(
    # conn comes first: Python doesn't allow a parameter without a default
    # after parameters that have one.
    conn: DbConnection,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    documents = await document_repository.list_documents(
        conn,
        limit=limit,
        offset=offset,
    )

    # Pydantic can't read an asyncpg Record directly (it is neither a dict nor an
    # object with attributes), so turn each row into a dict first.
    return {
        "items": [dict(document) for document in documents],
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
async def get_document_by_id(
    document_id: UUID,
    conn: DbConnection,
):
    document = await document_repository.get_document(
        conn,
        document_id,
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    return dict(document)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_document(
    document_id: UUID,
    conn: DbConnection,
):
    document = await document_repository.get_document(
        conn,
        document_id,
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    await document_repository.delete_document(
        conn,
        document_id,
    )

    # The row is gone, and its chunks with it (ON DELETE CASCADE). Now remove the
    # uploaded file, or it stays on disk forever. A leftover file is harmless,
    # so a failure here is only logged.
    try:
        (settings.storage_dir / document["storage_key"]).unlink(missing_ok=True)
    except OSError:
        logger.warning(
            "Could not delete stored file %s",
            document["storage_key"],
            exc_info=True,
        )