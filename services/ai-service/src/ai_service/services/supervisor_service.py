
from typing import Any
from uuid import UUID

import asyncpg

from ai_service.agent.context import AgentContext
from ai_service.services.conversation_context_service import (
    load_chat_history,
    save_turn,
)


def extract_sources(messages: list) -> list[dict]:
    """Collect unique document sources returned by the Policy Agent."""

    sources_by_id = {}

    for message in messages:
        artifact = getattr(message, "artifact", None)

        if not isinstance(artifact, list):
            continue

        for source in artifact:
            if not isinstance(source, dict):
                continue

            chunk_id = source.get("chunk_id")

            if chunk_id:
                sources_by_id[chunk_id] = source

    return list(sources_by_id.values())


async def answer_with_supervisor(
    graph,
    conn: asyncpg.Connection,
    pool,
    question: str,
    conversation_id: UUID,
    user_id: UUID,
    token: str,
    *,
    metadata_filter: dict[str, Any] | None = None,
) -> dict:
    """Execute the Supervisor and persist the customer-facing conversation."""

    # 1. Load existing customer conversation history.
    chat_history = await load_chat_history(
        conn,
        conversation_id=conversation_id,
        user_id=user_id,
    )

    # 2. Prepare the initial Supervisor state.
    initial_state = {
        "messages": [
            *chat_history,
            {"role": "user", "content": question},
        ],
        "model_calls": 0,
    }

    # 3. Prepare trusted request context.
    context = AgentContext(
        pool=pool,
        token=token,
        user_id=user_id,
        conversation_id=conversation_id,
        metadata_filter=metadata_filter,
    )

    # 4. Execute the Supervisor.
    result = await graph.ainvoke(
        initial_state,
        config={
            "configurable": {
                "thread_id": f"{conversation_id}:supervisor",
            }
        },
        context=context,
    )

    # 5. Extract the final customer-facing answer.
    final_message = result["messages"][-1]
    answer = str(final_message.content)

    # 6. Extract document sources from specialist tool artifacts.
    sources = extract_sources(result["messages"])

    # 7. Save the completed customer-facing turn.
    await save_turn(
        conn,
        conversation_id=conversation_id,
        user_id=user_id,
        question=question,
        answer=answer,
    )

    return {
        "answer": answer,
        "sources": sources,
    }
