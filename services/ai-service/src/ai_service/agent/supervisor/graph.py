from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from ai_service.agent.context import AgentContext
from ai_service.agent.supervisor.nodes import call_model
from ai_service.agent.supervisor.routing import route_after_model
from ai_service.agent.supervisor.state import SupervisorState
from ai_service.agent.supervisor.tools import build_supervisor_tools


def build_supervisor_graph(rag_graph, checkpointer):
    tools = build_supervisor_tools(rag_graph, checkpointer)

    async def call_model_node(state: SupervisorState) -> dict:
        return await call_model(state, tools)

    builder = StateGraph(
        SupervisorState,
        context_schema=AgentContext,
    )

    builder.add_node("call_model", call_model_node)
    builder.add_node("tools", ToolNode(tools))

    builder.add_edge(START, "call_model")
    builder.add_conditional_edges(
        "call_model",
        route_after_model,
        ["tools", END],
    )
    builder.add_edge("tools", "call_model")

    return builder.compile(checkpointer=checkpointer, name="supervisor")
