import re
from time import perf_counter
from uuid import UUID, uuid4

from fastapi import status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.providers.llm import (
    LLMProvider,
    LLMProviderError,
    MockLLMProvider,
    OpenAICompatibleProvider,
)
from app.repositories.llm_log_repository import LLMLogRepository

DEFAULT_PROMPT_VERSION = "default"
SUCCESS_STATUS = "SUCCESS"
ERROR_STATUS = "ERROR"

_BEARER_TOKEN_RE = re.compile(r"Bearer\s+[A-Za-z0-9._\-]+", re.IGNORECASE)
_COMMON_API_KEY_RE = re.compile(r"\b(sk-[A-Za-z0-9._\-]+)\b")
_KEY_VALUE_RE = re.compile(
    r"((?:api[_-]?key|token|authorization)\s*[:=]\s*)['\"]?[^'\"\s,]+",
    re.IGNORECASE,
)


class LLMService:
    """Application service for text generation and LLM call audit logging."""

    def __init__(
        self,
        *,
        provider: LLMProvider,
        session: Session,
        repository: LLMLogRepository | None = None,
    ) -> None:
        self.provider = provider
        self.session = session
        self.repository = repository or LLMLogRepository(session)

    def generate_text(
        self,
        prompt: str,
        *,
        prompt_version: str = DEFAULT_PROMPT_VERSION,
        report_id: UUID | None = None,
    ) -> str:
        """Generate text and persist an audit log for the provider call."""

        started_at = perf_counter()

        try:
            response = self.provider.generate_text(prompt)
        except LLMProviderError as exc:
            request_id = f"llm_{uuid4().hex}"
            self._write_error_log(
                request_id=request_id,
                prompt_version=prompt_version,
                report_id=report_id,
                latency_ms=self._elapsed_ms(started_at),
                error_message=self._sanitize_error_message(str(exc)),
            )
            raise AppError(
                code="LLM_PROVIDER_ERROR",
                message="LLM provider failed",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"requestId": request_id},
            ) from exc
        except Exception as exc:
            request_id = f"llm_{uuid4().hex}"
            self._write_error_log(
                request_id=request_id,
                prompt_version=prompt_version,
                report_id=report_id,
                latency_ms=self._elapsed_ms(started_at),
                error_message="Unexpected LLM provider error",
            )
            raise AppError(
                code="LLM_PROVIDER_ERROR",
                message="LLM provider failed",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"requestId": request_id},
            ) from exc

        self.repository.create(
            request_id=response.request_id,
            report_id=report_id,
            model_name=response.model_name,
            prompt_version=prompt_version,
            prompt_tokens=response.usage.prompt_tokens,
            completion_tokens=response.usage.completion_tokens,
            total_tokens=response.usage.total_tokens,
            latency_ms=self._elapsed_ms(started_at),
            status=SUCCESS_STATUS,
        )
        self.session.commit()
        return response.text

    def _write_error_log(
        self,
        *,
        request_id: str,
        prompt_version: str,
        report_id: UUID | None,
        latency_ms: int,
        error_message: str,
    ) -> None:
        self.repository.create(
            request_id=request_id,
            report_id=report_id,
            model_name=self.provider.model_name,
            prompt_version=prompt_version,
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0,
            latency_ms=latency_ms,
            status=ERROR_STATUS,
            error_message=error_message[:1000],
        )
        self.session.commit()

    def _elapsed_ms(self, started_at: float) -> int:
        return max(0, round((perf_counter() - started_at) * 1000))

    def _sanitize_error_message(self, message: str) -> str:
        sanitized = _BEARER_TOKEN_RE.sub("Bearer [REDACTED]", message)
        sanitized = _COMMON_API_KEY_RE.sub("[REDACTED]", sanitized)
        return _KEY_VALUE_RE.sub(r"\1[REDACTED]", sanitized)


def build_llm_provider(settings: Settings | None = None) -> LLMProvider:
    """Build the configured LLM provider.

    Missing or blank `LLM_API_KEY` intentionally selects `MockLLMProvider` so
    local development and CI never require real credentials.
    """

    settings = settings or get_settings()
    api_key = settings.llm_api_key
    if api_key is None or not api_key.get_secret_value().strip():
        return MockLLMProvider()

    if not settings.llm_model or not settings.llm_model.strip():
        raise AppError(
            code="LLM_CONFIGURATION_ERROR",
            message="LLM_MODEL is required when LLM_API_KEY is configured",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=None,
        )

    return OpenAICompatibleProvider(
        base_url=settings.llm_base_url,
        api_key=api_key,
        model=settings.llm_model,
        timeout_seconds=settings.llm_timeout_seconds,
    )

