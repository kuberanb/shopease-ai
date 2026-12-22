
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from ai_service.core.config import get_settings
from ai_service.core.db import Connection
from ai_service.api.dependencies import get_db
from ai_service.services.ingestion_service import (
    upload_and_ingest_document,
)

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
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    conn: Connection = Depends(get_db),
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

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        document = await upload_and_ingest_document(
            conn,
            filename=file.filename,
            content_type=file.content_type or "application/octet-stream",
            file_size=file_size,
            storage_key=stored_filename,
            file_path=file_path,
        )

        return {
            "id": str(document["id"]),
            "filename": document["filename"],
            "status": document["status"],
            "message": "Document uploaded and processed successfully.",
        }

    except HTTPException:
        file_path.unlink(missing_ok=True)
        raise

    except Exception as exc:
        # Keep the file when ingestion fails so it can be reprocessed.
        raise HTTPException(
            status_code=500,
            detail="Document ingestion failed.",
        ) from exc

    finally:
        await file.close()
