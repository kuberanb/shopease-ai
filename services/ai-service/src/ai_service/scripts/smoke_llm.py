import asyncio

from langchain_core.messages import HumanMessage, SystemMessage

from ai_service.clients.llm import get_fast_llm


async def main() -> None:
    llm = get_fast_llm()

    messages = [
        SystemMessage(
            content=(
                "You are a customer support assistant "
                "for an ecommerce store."
            )
        ),
        HumanMessage(
            content="Greet a customer in one short sentence."
        ),
    ]

    response = await llm.ainvoke(messages)

    print("Model response:")
    print(response.content)

    print("\nUsage metadata:")
    print(response.usage_metadata)


if __name__ == "__main__":
    asyncio.run(main())