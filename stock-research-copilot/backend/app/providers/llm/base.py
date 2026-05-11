from abc import ABC, abstractmethod
from dataclasses import dataclass


class LLMProviderError(Exception):
    """Raised when an LLM provider cannot return a usable text response."""


@dataclass(frozen=True)
class LLMUsage:
    """Token usage reported by an LLM provider."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


@dataclass(frozen=True)
class LLMResponse:
    """Normalized text response returned by any LLM provider."""

    text: str
    model_name: str
    request_id: str
    usage: LLMUsage


class LLMProvider(ABC):
    """Abstract LLM provider contract used by the business layer.

    Services depend on this interface rather than a concrete model vendor. Raw
    model output must still be validated by report/compliance services before it
    is shown to users or persisted as a research report.
    """

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the configured model name used for audit logs."""

    @abstractmethod
    def generate_text(self, prompt: str) -> LLMResponse:
        """Generate plain text for a prompt."""
