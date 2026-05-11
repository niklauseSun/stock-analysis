from decimal import Decimal
from uuid import UUID

from app.models import LLMCallLog
from app.repositories.base import BaseRepository


class LLMLogRepository(BaseRepository[LLMCallLog]):
    """Repository for LLM call audit logs."""

    model = LLMCallLog

    def create(
        self,
        *,
        request_id: str,
        model_name: str,
        prompt_version: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        status: str,
        report_id: UUID | None = None,
        cost: Decimal | None = None,
        latency_ms: int | None = None,
        error_message: str | None = None,
    ) -> LLMCallLog:
        llm_call_log = LLMCallLog(
            request_id=request_id,
            report_id=report_id,
            model_name=model_name,
            prompt_version=prompt_version,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cost=cost,
            latency_ms=latency_ms,
            status=status,
            error_message=error_message,
        )
        return self.add(llm_call_log)
