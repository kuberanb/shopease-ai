from typing import Literal

from pydantic import BaseModel, Field

# Why a question is blocked.
BlockedCategory = Literal[
    "prompt_injection",
    "other_customer_data",
    "harmful",
    "off_topic",
]


class GuardrailVerdict(BaseModel):
    """The shape the guardrail LLM must reply in."""

    category: Literal["safe"] | BlockedCategory = Field(
        description="The one category that fits the message."
    )


class GuardrailResult(BaseModel):
    """What check_question returns."""

    allowed: bool
    message: str = ""  # why the question was rejected, for the customer
