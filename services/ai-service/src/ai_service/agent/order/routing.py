
from langgraph.graph import END

from ai_service.agent.context import get_tool_calls
from ai_service.agent.order.state import OrderState


def route_after_model(state: OrderState) -> str:
    tool_calls = get_tool_calls(state)

    if not tool_calls:
        return END

    # Intercept cancellation before ToolNode executes it.
    if any(
        tool_call["name"] == "cancel_my_order"
        for tool_call in tool_calls
    ):
        return "prepare_action"

    return "tools"


def route_after_approval(state: OrderState) -> str:
    if state.get("approval_status") == "approved":
        return "execute_action"

    return "handle_rejection"
