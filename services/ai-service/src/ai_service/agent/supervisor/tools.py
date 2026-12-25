from datetime import date, timedelta
from typing import cast

from langchain.tools import ToolRuntime, tool
from langchain_core.tools import BaseTool

from ai_service.agent.context import AgentContext
from ai_service.core.db import Connection
from ai_service.services.rag_service import answer_question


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
        if day.weekday() != 6:  # 6 is Sunday
            count -= 1
    return day


def build_supervisor_tools(rag_graph) -> list[BaseTool]:
    """The supervisor's tools: its two specialists and a date calculator."""

    @tool(response_format="content_and_artifact")
    async def ask_policy_agent(
        question: str,
        runtime: ToolRuntime[AgentContext],
    ) -> tuple[str, list[dict]]:
        """Ask about the store's policies: returns, refunds, cancellation, cash on
        delivery, shipping fees, and delivery times for a city."""
        context = runtime.context

        async with context.pool.acquire() as conn:
            result = await answer_question(
                graph=rag_graph,
                conn=cast(Connection, conn),  # see get_db
                question=question,
                conversation_id=context.conversation_id,
                user_id=context.user_id,
                metadata_filter=context.metadata_filter,
            )

        # The LLM reads the answer. The sources stay on the message as its artifact.
        return result["answer"], result["sources"]

    # TODO: switch this on when the order agent (agent/order/) exists. It needs:
    #   import logging
    #   from langchain_core.messages import HumanMessage
    #   from langgraph.errors import GraphBubbleUp
    #   from ai_service.agent.order.graph import get_order_graph
    #   logger = logging.getLogger(__name__)
    # Then add ask_order_agent to the list below.
    #
    # @tool
    # async def ask_order_agent(
    #     request: str,
    #     runtime: ToolRuntime[AgentContext],
    # ) -> str:
    #     """Ask about the customer's own orders or spending, cancel an order, or
    #     find products. A product name or "the last order" is enough to find an
    #     order: no order number is needed."""
    #     try:
    #         order_graph = await get_order_graph()
    #
    #         result = await order_graph.ainvoke(
    #             {"messages": [HumanMessage(request)], "model_calls": 0},
    #             context=runtime.context,
    #         )
    #     except GraphBubbleUp:
    #         # Not an error: the agent waits for the customer to confirm.
    #         raise
    #     except Exception:
    #         # It may have failed after a cancellation, so don't say nothing changed.
    #         logger.exception("The order agent failed.")
    #         return (
    #             "The order system had a problem, so the result is not known. "
    #             "Tell the customer to check My orders and to try again later."
    #         )
    #
    #     return result["messages"][-1].text

    return [ask_policy_agent, add_business_days]
