
from typing import Any
from typing_extensions import TypedDict


class RAGState(TypedDict):
    question:str
    metadata_filter:dict[str,Any]
    chunks:list[dict[str,Any]]
    context:str
    answer:str