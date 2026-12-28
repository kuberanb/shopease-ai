
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from ai_service.agent.order.approvals import approval_node
from ai_service.agent.order.nodes import (
    call_model,
    execute_action,
    handle_rejection,
    prepare_action,
)
from ai_service.agent.order.routing import (
    route_after_approval,
    route_after_model,
)
from ai_service.agent.order.state import OrderState


def build_order_graph(
    tools: list[BaseTool],
    checkpointer=None,
):
    """Without a checkpointer, the graph uses the one of the graph that runs it."""

    # The LLM may ask for a cancellation, but this node can't run it.
    model_tools = [
        tool for tool in tools
        if tool.name != "cancel_my_order"
    ]

    async def call_model_node(state: OrderState) -> dict:
        return await call_model(state, tools)

    async def execute_action_node(state: OrderState) -> dict:
        return await execute_action(state, tools)

    builder = StateGraph(OrderState)

    # Register nodes
    builder.add_node("call_model", call_model_node)
    builder.add_node("tools", ToolNode(model_tools))
    builder.add_node("prepare_action", prepare_action)
    builder.add_node("approval", approval_node)
    builder.add_node("execute_action", execute_action_node)
    builder.add_node("handle_rejection", handle_rejection)

    # Start
    builder.add_edge(START, "call_model")

    # LLM routing
    builder.add_conditional_edges(
        "call_model",
        route_after_model,
        ["tools", "prepare_action", END],
    )

    # Normal tool execution
    builder.add_edge("tools", "call_model")

    # Approval workflow
    builder.add_edge("prepare_action", "approval")

    builder.add_conditional_edges(
        "approval",
        route_after_approval,
        ["execute_action", "handle_rejection"],
    )

    # The LLM writes the answer, or goes on with the next order.
    builder.add_edge("execute_action", "call_model")
    builder.add_edge("handle_rejection", END)

    return builder.compile(
        checkpointer=checkpointer,
        name="order_agent",
    )
