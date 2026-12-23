

from pathlib import Path

from langchain_core.documents import Document
from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    TextLoader,
    CSVLoader,
)

SUPPORTED_LOADERS = {
    ".pdf": PyPDFLoader,
    ".docx": Docx2txtLoader,
    ".txt": TextLoader,
    ".csv": CSVLoader,
}

def load_document(file_path: str | Path) -> list[Document]:
    """Load a supported document and return LangChain Documents."""

    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    loader_class = SUPPORTED_LOADERS.get(path.suffix.lower())

    if loader_class is None:
        raise ValueError(
            f"Unsupported file format: {path.suffix}"
        )

    loader = loader_class(str(path))

    documents = loader.load()

    for document in documents:
        document.metadata["source"] = path.name

        if path.suffix.lower() == ".pdf":
            document.metadata["page_number"] = (
                document.metadata["page"] + 1
            )
    return documents

