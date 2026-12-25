
from typing import Any
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage


class RAGState(TypedDict):
    question: str
    retrieval_query: str
    chat_history: list[BaseMessage]
    metadata_filter: dict[str, Any] | None
    chunks: list[dict[str, Any]]
    context: str
    answer: str
