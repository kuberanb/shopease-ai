
from langchain_core.messages import HumanMessage, SystemMessage

from ai_service.clients.llm import get_fast_llm


SYSTEM_PROMPT = """
You are a query rewriting assistant for an ecommerce customer support system.

Your task is to rewrite the latest user question into a standalone question
using the previous conversation when necessary.

Rules:
1. Preserve the user's original intent.
2. Resolve references such as "it", "that", and "they" using conversation history.
3. Do not answer the question.
4. Do not add assumptions or information that the user did not provide.
5. If the question is already standalone, return it unchanged.
6. Return only the rewritten question.
"""


async def rewrite_query(
    question: str,
    chat_history: list,
) -> str:
    """Rewrite a follow-up question into a standalone question."""

    if not chat_history:
        return question

    llm = get_fast_llm()

    response = await llm.ainvoke(
        [
            SystemMessage(content=SYSTEM_PROMPT),
            *chat_history,
            HumanMessage(
                content=f"Latest user question:\n{question}"
            ),
        ]
    )

    rewritten_question = str(response.content).strip()

    return rewritten_question or question
