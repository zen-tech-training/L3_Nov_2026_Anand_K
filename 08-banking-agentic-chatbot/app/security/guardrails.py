
import re
from dataclasses import dataclass


@dataclass
class GuardrailResult:
    allowed: bool
    reason: str = ""


class BankingGuardrails:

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

    @classmethod
    def validate_output(cls, response: str) -> GuardrailResult:

        if not response:
            return GuardrailResult(
                False, "Empty response"
            )

        if len(response) > 5000:
            return GuardrailResult(
                False, "Response exceeds allowed length"
            )

        return GuardrailResult(True)
