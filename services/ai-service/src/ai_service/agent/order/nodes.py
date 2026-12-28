
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import BaseTool

from ai_service.agent.context import ask_llm, get_tool_calls
from ai_service.agent.order.prompts import SYSTEM_PROMPT
from ai_service.agent.order.state import OrderState


async def call_model(
    state: OrderState,
    tools: list[BaseTool],
) -> dict:
    """Call the LLM with the order agent's tools."""

    return await ask_llm(
        system_prompt=SYSTEM_PROMPT,
        state=state,
        tools=tools,
    )

def handle_rejection(state: OrderState) -> dict:
    pending_action = state["pending_action"]

    if pending_action is None:
        raise ValueError("There is no action to reject.")

    # A fixed answer. When the LLM wrote it, the supervisor often tried again.
    answer = (
        f"The customer was asked to approve this and said no: {pending_action['description']}. "
        "Nothing was changed. This is the customer's final decision."
    )

    return {
        "messages": [
            # OpenAI needs an answer to every tool call, also to a rejected one.
            *(
                ToolMessage(content=answer, tool_call_id=call["id"])
                for call in get_tool_calls(state)
            ),
            AIMessage(content=answer),
        ],
        "approval_status": "rejected",
        "pending_action": None,
    }

async def execute_action(
    state: OrderState,
    tools: list[BaseTool],
) -> dict:
    action = state["pending_action"]

    if action is None:
        raise ValueError("No pending action to execute.")

    # Find the MCP tool matching the approved action.
    action_tool = next(
        (
            tool for tool in tools
            if tool.name == action["action_type"]
        ),
        None,
    )

    if action_tool is None:
        raise ValueError("Action tool not found.")

    # The same call that prepare_action showed to the customer.
    approved_call = next(
        call for call in get_tool_calls(state)
        if call["name"] == action["action_type"]
    )

    # Execute only after approval. With the whole tool call, the result is a
    # ToolMessage, and its status is "error" when the store refused.
    result = await action_tool.ainvoke(approved_call)

    return {
        "messages": [result],
        "action_result": {
            "status": result.status,
            "result": result.content,
        },
        "pending_action": None,
    }


def prepare_action(state: OrderState) -> dict:
    tool_calls = get_tool_calls(state)

    cancel_call = next(
        call for call in tool_calls
        if call["name"] == "cancel_my_order"
    )

    order_number = cancel_call["args"]["order_number"]

    return {
        "pending_action": {
            "action_type": "cancel_my_order",
            "arguments": {
                "order_number": order_number,
            },
            "description": f"Cancel order {order_number}",
        },
        "approval_status": None,
        "action_result": None,
    }
