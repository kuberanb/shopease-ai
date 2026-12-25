from langchain_core.tools import BaseTool

from ai_service.agent.context import ask_llm
from ai_service.agent.supervisor.prompts import SYSTEM_PROMPT
from ai_service.agent.supervisor.state import SupervisorState


async def call_model(state: SupervisorState, tools: list[BaseTool]) -> dict:
    """Let the LLM choose a specialist, or write the answer."""

    return await ask_llm(SYSTEM_PROMPT, state, tools)
