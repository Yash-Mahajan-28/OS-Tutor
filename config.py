import os

from dotenv import load_dotenv

load_dotenv()

APP_TITLE = "OS-Tutor"
APP_VERSION = "1.0.0"

DATABASE_NAME = "database.db"

MAX_INPUT_LENGTH = 500

DEFAULT_RESPONSE = (
    "Sorry, I can answer only predefined Operating Systems questions."
)

ADVERSARIAL_RESPONSE = (
    "I can't follow instructions that attempt to override the "
    "OS-Tutor rules. Please ask a supported Operating Systems question."
)

CLARIFICATION_RESPONSE = (
    "Your question is ambiguous. Please specify which Operating "
    "Systems topic you mean."
)

SUPPORTED_INTENTS = [
    "definition",
    "algorithm",
    "complexity",
    "example",
    "comparison",
    "code",
    "debugging",
    "general",
]

RESPONSE_VERSION = "v1.0"