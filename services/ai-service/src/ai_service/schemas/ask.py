from pydantic import BaseModel, Field

from ai_service.schemas.document import DocType


class AskRequest(BaseModel):
    question: str = Field(min_length=1)
    doc_type: DocType | None = None


class SourceResponse(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    page_number: int | None = None
    content: str


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceResponse]