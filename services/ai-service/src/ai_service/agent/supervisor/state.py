from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class SupervisorState(TypedDict):
    """What the supervisor remembers during one run."""

    # The conversation, the tool calls and their results.
    # add_messages adds new messages to the list instead of replacing it.
    messages: Annotated[list[AnyMessage], add_messages]

    # How often the LLM was called in this run, so it can't loop forever.
    model_calls: int
