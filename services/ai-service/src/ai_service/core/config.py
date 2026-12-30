from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # OpenAI
    openai_api_key: SecretStr

    openai_fast_model: str = "gpt-4.1-mini"
    openai_answer_model: str = "gpt-4.1-mini"

    # Embeddings
    openai_embedding_model: str = "text-embedding-3-small"
    openai_embedding_dimensions: int = 1536

    # LLM configuration
    llm_timeout_seconds: int = Field(default=60, gt=0)
    llm_max_retries: int = Field(default=2, ge=0)

    # LangSmith
    langsmith_tracing: bool = False
    langsmith_api_key: SecretStr | None = None
    langsmith_project: str = "shopease-agentic-rag"

    # Existing MCP configuration
    mcp_server_url: str = "http://127.0.0.1:8002/mcp"

    # ecommerce-service checks the login tokens.
    ecommerce_api_url: str = "http://127.0.0.1:8000"
    ecommerce_timeout_seconds: float = Field(default=5.0, gt=0)

    rag_database_url: SecretStr
    rag_database_min_pool_size: int = Field(default=2, ge=1)
    rag_database_max_pool_size: int = Field(default=10, ge=1)

    # Redis holds the Celery queue and counts the requests of each user.
    redis_url: SecretStr = SecretStr("redis://127.0.0.1:6381/0")
    ask_limit_per_minute: int = Field(default=20, ge=1)
    upload_limit_per_minute: int = Field(default=10, ge=1)

    # Websites that may call this service from a browser (JSON list in .env).
    cors_origins: list[str] = ["http://localhost:3000"]

    storage_dir: Path = Path("storage/documents")

    # Retrieval: vector and keyword search each take retrieval_candidate_limit
    # chunks, and the reranker keeps the best retrieval_top_k.
    retrieval_candidate_limit: int = Field(default=20, ge=1, le=100)
    retrieval_top_k: int = Field(default=5, ge=1, le=100)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # pyright: ignore[reportCallIssue]  # values come from .env