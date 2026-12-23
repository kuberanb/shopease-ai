
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

# Policy category chosen at upload. Ingestion copies it into each chunk's
# metadata, so retrieval can filter with {"doc_type": "shipping"}.
DocType = Literal["return_refund", "cancellation", "cod", "shipping", "faq"]


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    content_type: str
    file_size: int
    doc_type: DocType | None
    status: str
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    limit: int
    offset: int