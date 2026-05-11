from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from fastapi import status

from app.core.errors import AppError
from app.schemas.announcement import AnnouncementSchema
from app.schemas.compliance import ComplianceResult
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.schemas.stock import StockSchema
from app.services.compliance_service import ComplianceService
from app.services.prompt_builder import REQUIRED_REPORT_SECTIONS, PromptBuilder


class TextGenerationService(Protocol):
    """Subset of LLMService required by report generation."""

    def generate_text(
        self,
        prompt: str,
        *,
        prompt_version: str,
        report_id: UUID | None = None,
    ) -> str:
        """Generate text from a prompt."""


class ReportGenerator:
    """Generate and validate a structured Markdown stock research report."""

    def __init__(
        self,
        *,
        llm_service: TextGenerationService,
        prompt_builder: PromptBuilder | None = None,
        compliance_service: ComplianceService | None = None,
    ) -> None:
        self.llm_service = llm_service
        self.prompt_builder = prompt_builder or PromptBuilder()
        self.compliance_service = compliance_service or ComplianceService()
        self.last_compliance_result: ComplianceResult | None = None

    @property
    def prompt_version(self) -> str:
        return self.prompt_builder.prompt_version

    def generate_report(
        self,
        *,
        stock: StockSchema,
        market_data: MarketDataSchema,
        news: Sequence[NewsItemSchema],
        announcements: Sequence[AnnouncementSchema],
        report_id: UUID | None = None,
    ) -> str:
        """Generate, validate, and compliance-rewrite a Markdown report."""

        prompt = self.prompt_builder.build_stock_report_prompt(
            stock=stock,
            market_data=market_data,
            news=news,
            announcements=announcements,
        )
        raw_report = self.llm_service.generate_text(
            prompt,
            prompt_version=self.prompt_version,
            report_id=report_id,
        ).strip()

        self._validate_report(
            report=raw_report,
            requires_insufficient_data_note=not news or not announcements,
        )
        compliance_review = self.compliance_service.check_and_rewrite(raw_report)
        self.last_compliance_result = compliance_review.compliance_result
        return compliance_review.text

    def _validate_report(self, *, report: str, requires_insufficient_data_note: bool) -> None:
        missing_sections = [
            section for section in REQUIRED_REPORT_SECTIONS if f"## {section}" not in report
        ]
        if missing_sections:
            raise AppError(
                code="REPORT_FORMAT_INVALID",
                message="Generated report is missing required sections",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"missingSections": missing_sections},
            )

        if requires_insufficient_data_note and "数据不足" not in report:
            raise AppError(
                code="REPORT_FORMAT_INVALID",
                message="Generated report must disclose insufficient source data",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"requiredPhrase": "数据不足"},
            )
