from typing import Protocol

from fastapi import status

from app.core.errors import AppError
from app.prompts.daily_report_v1 import DAILY_REPORT_PROMPT_VERSION, REQUIRED_DAILY_REPORT_SECTIONS
from app.schemas.compliance import ComplianceReview
from app.services.compliance_service import ComplianceService


class TextGenerationClient(Protocol):
    @property
    def provider(self):
        """Return the underlying provider for model audit metadata."""

    def generate_text(self, prompt: str, *, prompt_version: str, report_id=None) -> str:
        """Generate text from a prompt."""


class DailyReportGenerator:
    """Generate and compliance-check a watchlist daily report."""

    prompt_version = DAILY_REPORT_PROMPT_VERSION

    def __init__(
        self,
        *,
        llm_service: TextGenerationClient,
        compliance_service: ComplianceService | None = None,
    ) -> None:
        self.llm_service = llm_service
        self.compliance_service = compliance_service or ComplianceService()

    @property
    def model_name(self) -> str:
        return self.llm_service.provider.model_name

    def generate(self, prompt: str) -> ComplianceReview:
        raw_report = self.llm_service.generate_text(
            prompt,
            prompt_version=self.prompt_version,
        )
        self._validate_report_structure(raw_report)
        return self.compliance_service.check_and_rewrite(raw_report)

    def _validate_report_structure(self, report: str) -> None:
        missing_sections = [
            section for section in REQUIRED_DAILY_REPORT_SECTIONS if f"## {section}" not in report
        ]
        if missing_sections:
            raise AppError(
                code="DAILY_REPORT_FORMAT_INVALID",
                message="Generated daily report is missing required sections",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"missingSections": missing_sections},
            )
