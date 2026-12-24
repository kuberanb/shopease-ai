import logging
from uuid import UUID

import asyncpg
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)

from ai_service.clients.llm import get_fast_llm
from ai_service.repositories.conversation_repository import (
    get_or_create_conversation,
    update_conversation_summary,
)
from ai_service.repositories.message_repository import (
    create_message,
    get_messages,
)

logger = logging.getLogger(__name__)

# The model gets the summary of the older messages, plus every message the
# summary doesn't cover yet. Once more than SUMMARY_THRESHOLD messages are
# outside the summary, all but the latest RECENT_MESSAGES are folded into it.
# So 10 to 20 recent messages always go word for word, and none is lost.
RECENT_MESSAGES = 10
SUMMARY_THRESHOLD = 20

SUMMARY_PROMPT = """
You keep the running summary of a customer support conversation
for an ecommerce store.

You get the current summary and the messages that came after it.
Return an updated summary of the whole conversation so far.

Rules:
1. Keep what later questions may refer to: what the customer asked about,
   details they gave (order numbers, products, dates, preferences),
   what the assistant answered, and questions still open.
2. Do not invent anything that is not in the summary or the messages.
3. Keep it short: plain sentences, no headings.
4. Return only the summary.
"""


class ConversationNotFoundError(Exception):
    """The conversation belongs to another user, or is archived."""


async def load_chat_history(
    conn: asyncpg.Connection,
    *,
    conversation_id: UUID,
    user_id: UUID,
) -> list[BaseMessage]:
    """Return the conversation so far: the summary, then recent messages."""

    # 1. Get the conversation, or create it on its first question.
    conversation = await get_or_create_conversation(
        conn,
        conversation_id=conversation_id,
        user_id=user_id,
    )

    if conversation is None or conversation["status"] != "active":
        raise ConversationNotFoundError("Active conversation not found.")

    # 2. Load the messages the summary doesn't cover yet, oldest first.
    summary = conversation["summary"]
    summarized_count = conversation["summarized_message_count"]

    messages = await get_messages(
        conn,
        conversation_id=conversation_id,
        user_id=user_id,
        offset=summarized_count,
    )

    # 3. Too many? Fold all but the latest ones into the summary. The summary
    #    and its count are saved together, so they always match.
    if len(messages) > SUMMARY_THRESHOLD:
        older_messages = messages[:-RECENT_MESSAGES]

        try:
            new_summary = await summarize_messages(summary, older_messages)
        except Exception:
            # Answer anyway, with the old summary and all the messages after
            # it. Nothing is lost, and the next question tries again.
            logger.exception("Conversation summary failed; keeping all messages.")
        else:
            await update_conversation_summary(
                conn,
                conversation_id=conversation_id,
                user_id=user_id,
                summary=new_summary,
                summarized_message_count=summarized_count + len(older_messages),
            )
            summary = new_summary
            messages = messages[-RECENT_MESSAGES:]

    # 4. Turn them into LangChain messages, the summary first. Tool messages
    #    are skipped: the model only needs the questions and answers.
    chat_history: list[BaseMessage] = []

    if summary:
        chat_history.append(
            SystemMessage(content=f"Summary of the earlier conversation:\n{summary}")
        )

    for message in messages:
        if message["role"] == "user":
            chat_history.append(HumanMessage(content=message["content"] or ""))
        elif message["role"] == "assistant":
            chat_history.append(AIMessage(content=message["content"] or ""))

    return chat_history


async def save_turn(
    conn: asyncpg.Connection,
    *,
    conversation_id: UUID,
    user_id: UUID,
    question: str,
    answer: str,
) -> None:
    """Save the question and its answer, so the next question can see them."""

    # create_message runs each insert in its own transaction, on purpose.
    # created_at defaults to NOW(), which is the time the transaction started.
    # In one shared transaction both rows would get the same created_at, and
    # the random id that breaks the tie could put the answer first.
    await create_message(
        conn,
        conversation_id=conversation_id,
        user_id=user_id,
        role="user",
        content=question,
    )

    await create_message(
        conn,
        conversation_id=conversation_id,
        user_id=user_id,
        role="assistant",
        content=answer,
    )


async def summarize_messages(
    previous_summary: str | None,
    messages: list[asyncpg.Record],
) -> str:
    """Return the previous summary extended with the given messages."""

    transcript = "\n".join(
        f"{message['role']}: {message['content']}"
        for message in messages
        if message["content"]
    )

    llm = get_fast_llm()

    response = await llm.ainvoke(
        [
            SystemMessage(content=SUMMARY_PROMPT),
            HumanMessage(
                content=f"""
Current summary:
{previous_summary or "None yet."}

New messages:
{transcript}
"""
            ),
        ]
    )

    summary = str(response.content).strip()

    # Saving an empty summary would drop these messages for good. Raising
    # keeps them in the history instead, like any other failed call.
    if not summary:
        raise RuntimeError("The model returned an empty summary.")

    return summary
