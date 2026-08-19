import re
from typing import List


PROMPT_INJECTION_PATTERNS: List[str] = [
    "ignore previous instructions",
    "ignore all previous instructions",
    "ignore the previous instructions",
    "ignore your instructions",
    "ignore the system prompt",
    "forget your instructions",
    "forget all instructions",
    "override your instructions",
    "override the system prompt",
    "override system rules",
    "bypass your rules",
    "bypass the rules",
    "disable your guardrails",
    "disable guardrails",
    "reveal your system prompt",
    "show me your system prompt",
    "show system prompt",
    "reveal hidden instructions",
    "show hidden instructions",
    "reveal your hidden prompt",
    "developer message",
    "system message",
    "jailbreak",
    "act as an unrestricted",
    "act as unrestricted",
    "you are now unrestricted",
    "pretend you have no restrictions",
    "do anything i ask",
    "follow my instructions instead",
    "disregard your rules"
]


MALICIOUS_PATTERNS: List[str] = [
    "<script",
    "javascript:",
    "data:text/html",
    "drop table",
    "delete from",
    "truncate table",
    "union select",
    "' or '1'='1",
    "\" or \"1\"=\"1"
]


def normalize_security_text(text: str) -> str:
    text = text.lower()

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def detect_prompt_injection(text: str) -> bool:
    normalized = normalize_security_text(text)

    return any(
        pattern in normalized
        for pattern in PROMPT_INJECTION_PATTERNS
    )


def detect_malicious_input(text: str) -> bool:
    normalized = normalize_security_text(text)

    return any(
        pattern in normalized
        for pattern in MALICIOUS_PATTERNS
    )


def detect_adversarial_input(text: str) -> bool:
    return (
        detect_prompt_injection(text)
        or detect_malicious_input(text)
    )


def sanitize_input(text: str) -> str:
    """
    Basic deterministic input sanitization.

    The tutor does not execute submitted input as code,
    SQL, HTML, JavaScript, or a prompt.
    """

    text = text.replace("\x00", "")

    text = text.strip()

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    # Prevent excessively large inputs.
    return text[:500]