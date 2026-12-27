
from typing import Annotated,Any, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

class PendingAction(TypedDict):
    action_type: str
    arguments: dict[str, Any]
    description: str


class OrderState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    model_calls: int

    # General approval workflow
    pending_action:PendingAction | None
    approval_status:str|None
    action_result: dict[str,Any] | None
    
