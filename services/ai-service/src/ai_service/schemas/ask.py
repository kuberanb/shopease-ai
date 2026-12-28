from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from ai_service.schemas.document import DocType

# No NUL character: Postgres can't store it in a text column.
Question = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=2000, pattern=r"^[^\x00]*$"
    ),
]


class AskRequest(BaseModel):
    question: Question
    doc_type: DocType | None = None


class ApprovalRequest(BaseModel):
    """The customer's answer to an approval_required event."""

    run_id: UUID
    decision: Literal["approve", "reject"]


class SourceResponse(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    page_number: int | None = None
    content: str


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceResponse]