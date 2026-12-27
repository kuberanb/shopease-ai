from langgraph.graph import END

from ai_service.agent.context import get_tool_calls
from ai_service.agent.order.state import OrderState


def route_after_model(state: OrderState) -> str:
    if get_tool_calls(state):
        return "tools"

    return END

def route_after_approval(state:OrderState) -> str:
    if state.get("approval_status") == "approved":
        return "execute_action"

    return "handle_rejection"