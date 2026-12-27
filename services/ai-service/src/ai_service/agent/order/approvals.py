
from langgraph.types import interrupt
from ai_service.agent.order.state import OrderState

def approval_node(state:OrderState)-> dict:
    pending_action = state.get("pending_action")

    if pending_action is None:
        raise ValueError("No pending action found for approval")

    # Pause execution and request customer approval.
    decision = interrupt({
            "type": "approval_required",
            "action_type": pending_action["action_type"],
            "description": pending_action["description"],
            "arguments": pending_action["arguments"],
    })

    # Only an explicit approval can authorize execution.
    if decision == "approve":
        return {"approval_status": "approved"}
    return {"approval_status": "rejected"}
