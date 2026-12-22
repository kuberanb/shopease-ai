
from pathlib import Path

from langchain_core.documents import Document

from ai_service.rag.ingestion.loaders import load_document
from ai_service.rag.ingestion.splitter import get_text_splitter


def process_document(file_path: str | Path) -> list[Document]:
    """Load a document and split it into smaller chunks."""

    # 1. Load document
    documents = load_document(file_path)

    # 2. Create text splitter
    text_splitter = get_text_splitter()

    # 3. Split documents into smaller chunks
    chunks = text_splitter.split_documents(documents)

    # 4. Return processed chunks
    return chunks
