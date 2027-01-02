import re
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, ConfigDict, StringConstraints

from ai_service.schemas.document import DocType

# Unicode tags are invisible, and text direction controls show text in another order
# than the LLM reads it. Both can hide instructions. Zero-width joiners are not in
# the list, because Indian scripts and emojis need them.
HIDDEN_CHARACTERS = re.compile("[\U000e0000-\U000e007f\u202a-\u202e\u2066-\u2069]")


def remove_hidden_characters(value: Any) -> Any:
    return HIDDEN_CHARACTERS.sub("", value) if isinstance(value, str) else value


# No NUL character: Postgres can't store it in a text column.
Question = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=2000, pattern=r"^[^\x00]*$"
    ),
    # Runs first, so a question of hidden characters only counts as empty.
    BeforeValidator(remove_hidden_characters),
]


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: Question
    doc_type: DocType | None = None


class ApprovalRequest(BaseModel):
    """The customer's answer to an approval_required event."""

    model_config = ConfigDict(extra="forbid")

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