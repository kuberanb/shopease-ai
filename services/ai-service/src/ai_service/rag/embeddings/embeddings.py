
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings

from ai_service.core.config import get_settings


def get_embedding_model() -> OpenAIEmbeddings:
    """Create and return the OpenAI embedding model."""

    settings = get_settings()

    return OpenAIEmbeddings(
        model=settings.openai_embedding_model,
        api_key=settings.openai_api_key,
        # Without it, one lost answer would block the worker forever.
        timeout=settings.llm_timeout_seconds,
    )


def generate_embeddings(chunks: list[Document]) -> list[list[float]]:
    """Generate embeddings for multiple document chunks."""

    if not chunks:
        return []

    embedding_model = get_embedding_model()

    texts = [chunk.page_content for chunk in chunks]

    embeddings = embedding_model.embed_documents(texts)

    if len(embeddings) != len(chunks):
        raise ValueError("Embedding count does not match chunk count.")

    return embeddings
