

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

def _text_encoding(path: Path) -> str:
    """UTF-8, or cp1252 for a file saved by an older Windows program."""

    try:
        path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return "cp1252"

    return "utf-8-sig"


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

    # Without an encoding, Windows reads text as cp1252, and a rupee sign breaks.
    if path.suffix.lower() in (".txt", ".csv"):
        loader = loader_class(str(path), encoding=_text_encoding(path))
    else:
        loader = loader_class(str(path))

    documents = loader.load()

    for document in documents:
        document.metadata["source"] = path.name

        if path.suffix.lower() == ".pdf":
            document.metadata["page_number"] = (
                document.metadata["page"] + 1
            )
    return documents

