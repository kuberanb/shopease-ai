from langgraph.graph import END

from ai_service.agent.context import get_tool_calls
from ai_service.agent.supervisor.state import SupervisorState


def route_after_model(state: SupervisorState) -> str:
    """Run the tools the LLM chose. Without a choice, the answer is ready."""

    if get_tool_calls(state):
        return "tools"

    return END
