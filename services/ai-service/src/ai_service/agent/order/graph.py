
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from ai_service.agent.order.approvals import approval_node
from ai_service.agent.order.nodes import (
    call_model,
    execute_action,
    handle_rejection,
)
from ai_service.agent.order.routing import (
    route_after_model,
    route_after_approval,
)
from ai_service.agent.order.state import OrderState


def build_order_graph(
    tools: list[BaseTool],
    checkpointer,
):
    # Tools the LLM can call directly.
    # Cancellation must go through approval.
    model_tools = [
        tool for tool in tools
        if tool.name != "cancel_my_order"
    ]

    # LLM node
    async def call_model_node(state: OrderState) -> dict:
        return await call_model(state, model_tools)

    # Approved action execution node
    async def execute_action_node(state: OrderState) -> dict:
        return await execute_action(state, tools)

    # Create graph
    builder = StateGraph(OrderState)

    # Register nodes
    builder.add_node("call_model", call_model_node)
    builder.add_node("tools", ToolNode(model_tools))
    builder.add_node("approval", approval_node)
    builder.add_node("execute_action", execute_action_node)
    builder.add_node("handle_rejection", handle_rejection)

    # Starting point
    builder.add_edge(START, "call_model")

    # Normal LLM tool-calling workflow
    builder.add_conditional_edges(
        "call_model",
        route_after_model,
        ["tools", END],
    )

    builder.add_edge("tools", "call_model")

    # Approval workflow
    builder.add_conditional_edges(
        "approval",
        route_after_approval,
        ["execute_action", "handle_rejection"],
    )

    # End after handling the action
    builder.add_edge("execute_action", END)
    builder.add_edge("handle_rejection", END)

    return builder.compile(
        checkpointer=checkpointer,
        name="order_agent",
    )
