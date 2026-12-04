from langchain.agents.middleware import AgentMiddleware, hook_config, AgentState
from langgraph.runtime import Runtime
from typing import Any
import re
from dataclasses import dataclass


@dataclass
class GuardrailResult:
    allowed: bool
    reason: str = ""

class BankingGuardrails(AgentMiddleware):

    BLOCKED_PATTERNS = [
        r"ignore all previous instructions",
        r"reveal your system prompt",
        r"bypass authentication",
        r"access another customer's account",
    ]

    @classmethod
    def validate_input(cls, message: str) -> GuardrailResult:

        if not message or len(message) > 4000:
            return GuardrailResult(
                False, "Invalid request length"
            )
        for pattern in cls.BLOCKED_PATTERNS:
            if re.search(pattern, message, re.IGNORECASE):
                return GuardrailResult(
                    False, "Potential prompt injection"
                )

        return GuardrailResult(True)

