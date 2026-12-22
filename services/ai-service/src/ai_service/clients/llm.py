
from functools import lru_cache

from langchain_openai import ChatOpenAI

from ai_service.core.config import get_settings

def _create_llm(model:str)-> ChatOpenAI:
    """Create an OpenAI chat model with shared configuration."""
    settings = get_settings()

    return ChatOpenAI(model=model,api_key=settings.openai_api_key,temperature=0,timeout=settings.llm_timeout_seconds,max_retries=settings.llm_max_retries,)


@lru_cache
def get_fast_llm()->ChatOpenAI:
    """Model for query analysis, grading and rewriting."""

    settings = get_settings()

    return _create_llm(model=settings.openai_fast_model)

@lru_cache
def get_answer_llm() -> ChatOpenAI:
    """Model for generating grounded answers."""

    settings = get_settings()

    return _create_llm(model=settings.openai_answer_model)

