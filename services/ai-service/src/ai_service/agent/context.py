"""What the supervisor and the order agent share."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from langchain_core.messages import SystemMessage, ToolCall
from langchain_core.tools import BaseTool

from ai_service.clients.llm import get_answer_llm
from ai_service.core.db import Pool

# India has no daylight saving time.
STORE_TIME = timezone(timedelta(hours=5, minutes=30))

# So an agent can't loop forever.
MAX_MODEL_CALLS = 8


@dataclass
class AgentContext:
    """What the tools need for this request. The LLM never sees it."""

    pool: Pool
    token: str = field(repr=False)  # so it never shows up in a log
    user_id: UUID
    conversation_id: UUID
    metadata_filter: dict[str, Any] | None = None


def add_today(system_prompt: str) -> str:
    """Add today's date to a system prompt. Without it, the LLM guesses the date."""

    today = datetime.now(UTC).astimezone(STORE_TIME)

    return f"{system_prompt}\nToday is {today:%A %Y-%m-%d}."


def get_tool_calls(state: Mapping[str, Any]) -> list[ToolCall]:
    """The tools the LLM asked for in its last reply. Empty means none."""

    return state["messages"][-1].tool_calls


async def ask_llm(
    system_prompt: str,
    state: Mapping[str, Any],
    tools: list[BaseTool],
) -> dict:
    """One LLM call. The reply is either tool calls or the final answer."""

    model_calls = state["model_calls"] + 1
    llm = get_answer_llm()

    # The last call gets no tools, so the LLM has to answer with what it knows.
    if model_calls < MAX_MODEL_CALLS:
        # One tool at a time: each cancellation gets its own approval.
        llm = llm.bind_tools(tools, parallel_tool_calls=False)

    reply = await llm.ainvoke(
        [SystemMessage(add_today(system_prompt)), *state["messages"]]
    )

    return {"messages": [reply], "model_calls": model_calls}
