import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from adversarial import detect_adversarial_input, sanitize_input
from config import (
    ADVERSARIAL_RESPONSE,
    CLARIFICATION_RESPONSE,
    DEFAULT_RESPONSE,
    RESPONSE_VERSION,
)
from prompts import SYSTEM_CONTRACT
from logger import log_interaction


BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_FILE = BASE_DIR / "templates.json"


class OSTutor:
    """
    Deterministic rule-based Operating Systems tutoring agent.

    The agent does not use an external LLM, API, vector database,
    or probabilistic model. Responses are retrieved directly from
    the predefined knowledge base.
    """

    def __init__(self) -> None:
        self.knowledge_base = self._load_knowledge_base()

    def _load_knowledge_base(self) -> Dict[str, Any]:
        try:
            with open(TEMPLATES_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)

            if "topics" not in data:
                raise ValueError("Knowledge base must contain 'topics'.")

            return data

        except (FileNotFoundError, json.JSONDecodeError, ValueError) as error:
            raise RuntimeError(
                f"Unable to load OS knowledge base: {error}"
            ) from error

    @staticmethod
    def normalize_text(text: str) -> str:
        text = text.lower()
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def detect_topic(
        self,
        question: str
    ) -> Tuple[Optional[Dict[str, Any]], float]:
        """
        Detect topic using deterministic keyword matching.

        Returns:
            (matched_topic, confidence)
        """

        normalized_question = self.normalize_text(question)

        best_topic: Optional[Dict[str, Any]] = None
        best_score = 0

        for topic in self.knowledge_base["topics"]:
            score = 0

            for keyword in topic["keywords"]:
                normalized_keyword = self.normalize_text(keyword)

                if normalized_keyword in normalized_question:
                    # Longer/more specific keywords receive more weight.
                    score += len(normalized_keyword.split())

            if score > best_score:
                best_score = score
                best_topic = topic

        if best_topic is None:
            return None, 0.0

        confidence = min(1.0, best_score / 4)

        return best_topic, confidence

    def classify_intent(self, question: str) -> str:
        """
        Optimization 2:
        Rule-based intent classification.

        The classifier detects the student's learning objective
        before selecting the predefined response.
        """

        normalized = self.normalize_text(question)

        intent_patterns = {
            "debugging": [
                "debug",
                "debugging",
                "error",
                "fix",
                "issue",
                "not working",
                "wrong output",
                "why is my code",
                "why does my code"
            ],
            "comparison": [
                "compare",
                "difference between",
                "different between",
                "vs",
                "versus",
                "distinguish",
                "difference"
            ],
            "complexity": [
                "complexity",
                "time complexity",
                "space complexity",
                "big o",
                "big-o",
                "order of"
            ],
            "algorithm": [
                "algorithm",
                "steps",
                "procedure",
                "how does",
                "how do",
                "working",
                "works",
                "explain the algorithm"
            ],
            "example": [
                "example",
                "give an example",
                "real life example",
                "real world example",
                "illustrate"
            ],
            "code": [
                "code",
                "program",
                "implementation",
                "implement",
                "python code",
                "java code",
                "c code",
                "c++ code",
                "write a program"
            ],
            "definition": [
                "what is",
                "what are",
                "define",
                "definition",
                "meaning",
                "explain",
                "tell me about"
            ]
        }

        for intent, patterns in intent_patterns.items():
            for pattern in patterns:
                if pattern in normalized:
                    return intent

        return "general"

    def find_ambiguity(
        self,
        question: str
    ) -> Optional[List[str]]:
        """
        Optimization 4:
        Clarification Agent.

        Detects broad questions where multiple OS topics
        could reasonably match.
        """

        normalized = self.normalize_text(question)

        if normalized in {
            "scheduling",
            "explain scheduling",
            "what is scheduling",
            "tell me about scheduling"
        }:
            return [
                "CPU Scheduling",
                "Disk Scheduling"
            ]

        if normalized in {
            "memory",
            "explain memory",
            "what is memory",
            "tell me about memory"
        }:
            return [
                "Memory Management",
                "Paging",
                "Segmentation",
                "Virtual Memory"
            ]

        if normalized in {
            "synchronization",
            "explain synchronization",
            "what is synchronization"
        }:
            return [
                "Process Synchronization",
                "Semaphore"
            ]

        return None

    def build_clarification_response(
        self,
        options: List[str]
    ) -> str:
        options_text = "\n".join(
            f"{index}. {option}"
            for index, option in enumerate(options, start=1)
        )

        return (
            f"{CLARIFICATION_RESPONSE}\n\n"
            f"Possible topics:\n"
            f"{options_text}\n\n"
            f"Please ask your question again with a specific topic."
        )

    def retrieve_response(
        self,
        topic: Dict[str, Any],
        intent: str
    ) -> str:
        responses = topic.get("responses", {})

        selected = responses.get(intent)

        if selected is None:
            selected = responses.get("general")

        if selected is None:
            return DEFAULT_RESPONSE

        return self._format_response(selected)

    def _format_response(self, response_data: Dict[str, str]) -> str:
        """
        Optimization 10:
        Response refinement.

        Every normal response follows the same deterministic
        structure without changing the predefined content.
        """

        topic = response_data.get("topic", "Operating Systems")

        content_parts = [
            f"### {topic}"
        ]

        field_order = [
            ("definition", "Definition"),
            ("algorithm", "Algorithm"),
            ("complexity", "Complexity"),
            ("example", "Example"),
            ("comparison", "Comparison"),
            ("code", "Implementation"),
            ("debugging", "Debugging")
        ]

        for field, heading in field_order:
            value = response_data.get(field)

            if value:
                content_parts.append(
                    f"**{heading}**\n{value}"
                )

        content_parts.append(
            f"**Response Version:** {RESPONSE_VERSION}"
        )

        return "\n\n".join(content_parts)

    def answer(self, question: str) -> Dict[str, Any]:
        """
        Main deterministic agent workflow.

        Controlled pipeline:

        Input
          ↓
        Sanitization
          ↓
        Adversarial detection
          ↓
        Ambiguity detection
          ↓
        Topic detection
          ↓
        Intent classification
          ↓
        Template retrieval
          ↓
        Response refinement
          ↓
        Logging
        """

        start_time = time.perf_counter()

        original_question = question

        question = sanitize_input(question)

        if not question:
            response = DEFAULT_RESPONSE

            response_time = self._response_time(start_time)

            log_interaction(
                question=original_question,
                topic="unknown",
                intent="general",
                response=response,
                response_time=response_time,
                blocked=False
            )

            return {
                "response": response,
                "topic": "unknown",
                "intent": "general",
                "confidence": 0.0,
                "blocked": False,
                "clarification": False,
                "response_time": response_time
            }

        # Adversarial guardrail.
        if detect_adversarial_input(question):
            response = ADVERSARIAL_RESPONSE

            response_time = self._response_time(start_time)

            log_interaction(
                question=original_question,
                topic="security",
                intent="adversarial",
                response=response,
                response_time=response_time,
                blocked=True
            )

            return {
                "response": response,
                "topic": "security",
                "intent": "adversarial",
                "confidence": 1.0,
                "blocked": True,
                "clarification": False,
                "response_time": response_time
            }

        # Optimization 4: clarification.
        ambiguity = self.find_ambiguity(question)

        if ambiguity:
            response = self.build_clarification_response(ambiguity)

            response_time = self._response_time(start_time)

            log_interaction(
                question=original_question,
                topic="ambiguous",
                intent="clarification",
                response=response,
                response_time=response_time,
                blocked=False
            )

            return {
                "response": response,
                "topic": "ambiguous",
                "intent": "clarification",
                "confidence": 0.0,
                "blocked": False,
                "clarification": True,
                "response_time": response_time
            }

        # Topic detection.
        topic, confidence = self.detect_topic(question)

        if topic is None:
            response = DEFAULT_RESPONSE

            response_time = self._response_time(start_time)

            log_interaction(
                question=original_question,
                topic="unknown",
                intent="general",
                response=response,
                response_time=response_time,
                blocked=False
            )

            return {
                "response": response,
                "topic": "unknown",
                "intent": "general",
                "confidence": 0.0,
                "blocked": False,
                "clarification": False,
                "response_time": response_time
            }

        # Optimization 2: intent classification.
        intent = self.classify_intent(question)

        # Retrieve predefined response.
        response = self.retrieve_response(
            topic,
            intent
        )

        response_time = self._response_time(start_time)

        log_interaction(
            question=original_question,
            topic=topic["name"],
            intent=intent,
            response=response,
            response_time=response_time,
            blocked=False
        )

        return {
            "response": response,
            "topic": topic["name"],
            "intent": intent,
            "confidence": round(confidence, 2),
            "blocked": False,
            "clarification": False,
            "response_time": response_time
        }

    @staticmethod
    def _response_time(start_time: float) -> float:
        return round(
            (time.perf_counter() - start_time) * 1000,
            3
        )


def create_tutor() -> OSTutor:
    """
    Factory function used by the Streamlit application.
    """
    return OSTutor()