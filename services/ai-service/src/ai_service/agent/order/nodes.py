
from langchain_core.messages import AIMessage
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

    action = pending_action["action_type"]

    return {
        "messages": [
            AIMessage(
                content=f"Your {action.replace('_', ' ')} request was not approved. No changes were made."
            )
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

    # Execute only after approval. Passing the whole tool call returns a ToolMessage.
    tool_call = get_tool_calls(state)[0]
    result = await action_tool.ainvoke(
        {**tool_call, "args": action["arguments"]}
    )

    return {
        "messages": [result],  # the LLM needs the result of its tool call
        "action_result": {
            "status": "success",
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


