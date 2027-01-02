"""Run the supervisor for a customer and stream what happens.

How a question flows through this file:

    answer_with_supervisor   a new question            \
                                                         > _start_run > _run_supervisor
    resume_with_supervisor   an "approve" or "reject"  /

_run_supervisor works in the background and puts events into a queue. The route
reads the events from that queue and sends them to the browser.

For a new question, the guardrail checks the question at the same time. Nothing is
shown or saved before its verdict. If it blocks the question, the run is cancelled.
"""

import asyncio
import logging
from collections.abc import AsyncIterator, Iterator
from typing import Any, cast
from uuid import UUID, uuid4

from langchain_core.messages import AIMessageChunk, HumanMessage
from langgraph.types import Command

from ai_service.agent.context import AgentContext
from ai_service.core.db import Connection
from ai_service.schemas.ask import AskResponse
from ai_service.schemas.guardrail import GuardrailResult
from ai_service.services.conversation_context_service import (
    load_chat_history,
    save_turn,
)
from ai_service.services.guardrail_service import check_question

logger = logging.getLogger(__name__)

# One event of the answer stream: its name and its data.
type Event = tuple[str, dict[str, Any]]

# What the customer reads while a tool works.
STEP_TEXTS = {
    "ask_policy_agent": "Checking the store policies",
    "ask_order_agent": "Asking the order agent",
    "add_business_days": "Working out the dates",
    "get_my_orders": "Looking up your orders",
    "get_order_details": "Looking up your order",
    "find_orders_with_product": "Looking for the order with this product",
    "get_my_spending": "Adding up your orders",
    "cancel_my_order": "Preparing the cancellation",
    "search_products": "Searching the store",
    "get_product_details": "Looking up the product",
}

ERROR_TEXT = (
    "Something went wrong. If you were cancelling an order, "
    "check your orders before you try again."
)

# The runs that work right now. asyncio needs this to keep a task alive, and it
# stops a double click from approving twice. It is per process: with several
# workers, the double click check would have to be in the database.
_running: dict[UUID, asyncio.Task] = {}


class NothingToApproveError(Exception):
    """No run with this id waits for this customer in this conversation."""


async def answer_with_supervisor(
    graph,
    pool,
    question: str,
    conversation_id: UUID,
    user_id: UUID,
    token: str,
    *,
    metadata_filter: dict[str, Any] | None = None,
) -> AsyncIterator[Event]:
    """Start a new question. Raises ConversationNotFoundError."""

    # The connection goes back to the pool before the LLM works, because the
    # policy agent needs one too.
    async with pool.acquire() as conn:
        chat_history = await load_chat_history(
            conn,
            conversation_id=conversation_id,
            user_id=user_id,
        )

    state = {
        "messages": [*chat_history, HumanMessage(content=question)],
        "model_calls": 0,
    }
    context = AgentContext(
        pool=pool,
        token=token,
        user_id=user_id,
        conversation_id=conversation_id,
        metadata_filter=metadata_filter,
    )

    # Start both at the same time. Every question is a run of its own, so approvals
    # can't get mixed up.
    guardrail = asyncio.create_task(check_question(question))
    run, events = _start_run(graph, state, context, uuid4(), guardrail)
    check = await guardrail

    if check.allowed:
        return _read_events(events)

    # Safe to stop: the graph changes no data before the customer approves it.
    run.cancel()

    # Not the question itself: it can hold private data.
    logger.warning(
        "Blocked a question: user=%s conversation=%s reason=%s",
        user_id,
        conversation_id,
        check.message,
    )
    return _blocked(check.message)


async def resume_with_supervisor(
    graph,
    pool,
    run_id: UUID,
    decision: str,
    conversation_id: UUID,
    user_id: UUID,
    token: str,
) -> AsyncIterator[Event]:
    """Continue a run after "approve" or "reject". Raises NothingToApproveError."""

    context = AgentContext(
        pool=pool,
        token=token,
        user_id=user_id,
        conversation_id=conversation_id,
    )

    saved_run = await graph.aget_state(_run_config(context, run_id))

    if not saved_run.interrupts or run_id in _running:
        raise NothingToApproveError("Nothing is waiting for your approval.")

    # No guardrail: the decision is one of two fixed words.
    _, events = _start_run(graph, Command(resume=decision), context, run_id)
    return _read_events(events)


def _start_run(
    graph,
    graph_input: dict | Command,
    context: AgentContext,
    run_id: UUID,
    guardrail: asyncio.Task[GuardrailResult] | None = None,
) -> tuple[asyncio.Task, asyncio.Queue[Event | None]]:
    """Start the run in the background. Returns its task and the queue of its events.

    In the background, it also finishes when the customer closes the page.
    Otherwise an approved cancellation might never reach the store.
    """

    events: asyncio.Queue[Event | None] = asyncio.Queue()

    async def run() -> None:
        try:
            await _run_supervisor(
                graph, graph_input, context, run_id, guardrail, events
            )
        finally:
            del _running[run_id]
            events.put_nowait(None)

    _running[run_id] = asyncio.create_task(run())

    return _running[run_id], events


async def _read_events(events: asyncio.Queue[Event | None]) -> AsyncIterator[Event]:
    """Pass the events on until None, which means the run is over."""

    while (event := await events.get()) is not None:
        yield event


async def _blocked(message: str) -> AsyncIterator[Event]:
    """The only event of a blocked question."""

    yield "blocked", {"message": message}


async def _run_supervisor(
    graph,
    graph_input: dict | Command,
    context: AgentContext,
    run_id: UUID,
    guardrail: asyncio.Task[GuardrailResult] | None,
    events: asyncio.Queue[Event | None],
) -> None:
    """Run the graph, and put everything the customer should see into events."""

    config = _run_config(context, run_id)
    waits_for_approval = False

    try:
        async for namespace, mode, data in graph.astream(
            graph_input,
            config=config,
            context=context,
            stream_mode=["updates", "messages"],
            subgraphs=True,  # also show what the order agent does
            # A new question can be cancelled, so it saves its state only at the end.
            # Otherwise LangGraph saves a row too late for the delete below. An
            # approved action saves every step.
            durability="async" if isinstance(graph_input, Command) else "exit",
        ):
            for event in _progress_events(namespace, mode, data):
                events.put_nowait(event)

        # The graph can be faster than the guardrail. Save nothing before its verdict.
        if guardrail and not (await guardrail).allowed:
            return

        # The graph stopped: it paused for an approval, or the answer is ready.
        saved_run = await graph.aget_state(config)

        if saved_run.interrupts:
            waits_for_approval = True
            approval = saved_run.interrupts[0].value
            request = {
                "run_id": str(run_id),
                "message": f"{approval['description']}? Please approve or reject.",
                "approval": approval,
            }
            events.put_nowait(("approval_required", request))
        else:
            response = await _save_answer(saved_run.values["messages"], context)
            events.put_nowait(("done", response))

    except Exception:
        # Too late for an error status code: the stream has usually started.
        logger.exception("The supervisor run failed.")
        events.put_nowait(("error", {"message": ERROR_TEXT}))

    finally:
        # Only a run that waits for an approval is still needed.
        if not waits_for_approval:
            await graph.checkpointer.adelete_thread(config["configurable"]["thread_id"])


def _progress_events(namespace: tuple, mode: str, data: Any) -> Iterator[Event]:
    """Turn one item of the graph's stream into "token" or "step" events.

    The namespace is empty for the supervisor, and filled for the order agent.
    """

    # A piece of text from an LLM. Only the supervisor writes to the customer.
    # The policy agent has no namespace either, so check the node's name too.
    if mode == "messages":
        message, metadata = data
        is_supervisor = not namespace and metadata["langgraph_node"] == "call_model"

        if is_supervisor and isinstance(message, AIMessageChunk) and message.text:
            yield "token", {"text": message.text}

    # An LLM call finished. Show the tools it asked for.
    elif "call_model" in data:
        agent = "order_agent" if namespace else "supervisor"

        for call in data["call_model"]["messages"][-1].tool_calls:
            text = STEP_TEXTS.get(call["name"], call["name"])
            yield "step", {"agent": agent, "text": text}


async def _save_answer(messages: list, context: AgentContext) -> dict:
    """Save the question and its answer, and return the data of "done"."""

    question = next(m.text for m in reversed(messages) if isinstance(m, HumanMessage))
    answer = messages[-1].text

    async with context.pool.acquire() as conn:
        await save_turn(
            cast(Connection, conn),
            conversation_id=context.conversation_id,
            user_id=context.user_id,
            question=question,
            answer=answer,
        )

    # Only the policy agent's messages have an artifact: its sources. By id, so
    # each source is listed once.
    sources = {
        source["chunk_id"]: source
        for message in messages
        for source in getattr(message, "artifact", None) or []
    }

    response = AskResponse.model_validate(
        {"answer": answer, "sources": list(sources.values())}
    )
    return response.model_dump()


def _run_config(context: AgentContext, run_id: UUID) -> dict:
    """The customer's id is part of the thread, so nobody can approve for others."""

    thread_id = f"{context.user_id}:{context.conversation_id}:{run_id}"

    return {"configurable": {"thread_id": thread_id}}
