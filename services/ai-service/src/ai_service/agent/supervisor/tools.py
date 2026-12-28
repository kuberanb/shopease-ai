
import logging
from datetime import date, timedelta
from typing import cast

from langchain.tools import ToolRuntime, tool
from langchain_core.messages import HumanMessage
from langchain_core.tools import BaseTool
from langgraph.errors import GraphBubbleUp

from ai_service.agent.context import AgentContext
from ai_service.agent.order.graph import build_order_graph
from ai_service.clients.mcp import load_tools
from ai_service.core.db import Connection
from ai_service.services.rag_service import answer_policy_question

logger = logging.getLogger(__name__)

ORDER_AGENT_FAILED = (
    "Error: the order system is not working right now, so this could not be answered. "
    "If this was a cancellation, it is not known whether it worked: tell the customer "
    "to check their orders on the website before trying again."
)


@tool
def add_business_days(start_date: date, min_days: int, max_days: int) -> str:
    """Return the dates that are min_days and max_days business days after start_date.

    Business days are Monday to Saturday. Public holidays are not taken into account.
    """
    if not 0 <= min_days <= max_days <= 60:
        return "Error: use 0 <= min_days <= max_days <= 60."

    first = _add_days(start_date, min_days)
    last = _add_days(start_date, max_days)

    return f"{first:%A %Y-%m-%d} to {last:%A %Y-%m-%d}."


def _add_days(day: date, count: int) -> date:
    while count > 0:
        day += timedelta(days=1)
        if day.weekday() != 6:
            count -= 1

    return day


def build_supervisor_tools(rag_graph) -> list[BaseTool]:
    """The supervisor's tools: its two specialists and a date calculator."""

    @tool(response_format="content_and_artifact")
    async def ask_policy_agent(
        question: str,
        runtime: ToolRuntime[AgentContext],
    ) -> tuple[str, list[dict]]:
        """Ask about the store's policies: returns, refunds, cancellation,
        cash on delivery, shipping fees, and delivery times for a city.
        """
        context = runtime.context

        async with context.pool.acquire() as conn:
            result = await answer_policy_question(
                graph=rag_graph,
                conn=cast(Connection, conn),
                question=question,
                metadata_filter=context.metadata_filter,
            )

        return result["answer"], result["sources"]

    @tool
    async def ask_order_agent(
        question: str,
        runtime: ToolRuntime[AgentContext],
    ) -> str:
        """Handle questions about the customer's own orders, order status,
        order details, spending, cancellation eligibility, and product discovery.

        Use this tool for customer-specific order information and product
        catalog questions. Do not use it for general store policy questions.
        """
        context = runtime.context

        try:
            # Load MCP tools with the authenticated customer's token.
            tools = await load_tools(context.token)

            # Build the Order Agent with this request's authenticated tools.
            order_graph = build_order_graph(tools=tools)

            # Invoke the Order Agent. It has no thread of its own, so its approval
            # pause also pauses the supervisor, and /approval continues both.
            result = await order_graph.ainvoke(
                {
                    "messages": [HumanMessage(content=question)],
                    "model_calls": 0,
                    "pending_action": None,
                    "approval_status": None,
                    "action_result": None,
                },
            )
        except GraphBubbleUp:
            # Not a failure: this is how LangGraph passes the approval pause on.
            raise
        except Exception:
            # For example, mcp-server is down. Policy questions still work.
            logger.exception("The order agent failed.")
            return ORDER_AGENT_FAILED

        return result["messages"][-1].content

    return [
        ask_policy_agent,
        ask_order_agent,
        add_business_days,
    ]
