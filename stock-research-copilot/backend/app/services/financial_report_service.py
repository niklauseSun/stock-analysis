from collections.abc import Mapping
from typing import Any, Protocol

from fastapi import status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.providers.financial_data import FinancialDataProvider, FinancialDataProviderError
from app.repositories.stock_reports import StockReportRepository
from app.schemas.analysis import AIReportSchema
from app.schemas.financial_report import (
    FinancialDataSchema,
    FinancialReportResponse,
)
from app.services.compliance_service import ComplianceService
from app.services.financial_ratio_calculator import FinancialRatioCalculator
from app.services.financial_report_generator import (
    FINANCIAL_REPORT_MODEL_NAME,
    FINANCIAL_REPORT_VERSION,
    FinancialReportGenerator,
)
from app.services.stock_resolver import StockResolver


class FinancialDataClient(Protocol):
    def get_financial_data(self, *, stock) -> Mapping[str, Any]:
        """Return raw structured financial data for a normalized stock."""


class FinancialReportService:
    """Build, compliance-check, persist, and return financial report interpretations."""

    def __init__(
        self,
        *,
        session: Session,
        stock_resolver: StockResolver,
        financial_data_provider: FinancialDataProvider,
        ratio_calculator: FinancialRatioCalculator | None = None,
        report_generator: FinancialReportGenerator | None = None,
        compliance_service: ComplianceService | None = None,
        report_repository: StockReportRepository | None = None,
    ) -> None:
        self.session = session
        self.stock_resolver = stock_resolver
        self.financial_data_provider = financial_data_provider
        self.ratio_calculator = ratio_calculator or FinancialRatioCalculator()
        self.report_generator = report_generator or FinancialReportGenerator()
        self.compliance_service = compliance_service or ComplianceService()
        self.report_repository = report_repository or StockReportRepository(session)

    def generate(self, symbol: str) -> FinancialReportResponse:
        stock = self.stock_resolver.resolve(symbol)

        try:
            financial_data = self._get_financial_data(stock)
            ratios = self.ratio_calculator.calculate(financial_data)
            raw_report = self.report_generator.generate(
                stock_name=stock.name,
                symbol=stock.symbol,
                financial_data=financial_data,
                ratios=ratios,
            )
            compliance_review = self.compliance_service.check_and_rewrite(raw_report)
            report = self.report_repository.create(
                user_id=None,
                symbol=stock.symbol,
                report_type="financial",
                input_query=symbol,
                market_data={},
                news=[],
                announcements=[],
                ai_report={
                    "content": compliance_review.text,
                    "format": "markdown",
                    "financial_data": financial_data.model_dump(mode="json"),
                    "ratios": ratios.model_dump(mode="json"),
                },
                compliance_result=compliance_review.compliance_result.model_dump(mode="json"),
                model_name=FINANCIAL_REPORT_MODEL_NAME,
                prompt_version=FINANCIAL_REPORT_VERSION,
            )
            self.session.commit()
            self.session.refresh(report)

            return FinancialReportResponse(
                report_id=report.id,
                stock=stock,
                financial_data=financial_data,
                ratios=ratios,
                ai_report=AIReportSchema(content=compliance_review.text),
                compliance_result=compliance_review.compliance_result,
                created_at=report.created_at,
            )
        except AppError:
            self.session.rollback()
            raise
        except Exception as exc:
            self.session.rollback()
            raise AppError(
                code="FINANCIAL_REPORT_FAILED",
                message="Financial report generation failed",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                details={"symbol": stock.symbol},
            ) from exc

    def _get_financial_data(self, stock) -> FinancialDataSchema:
        try:
            raw_data = self.financial_data_provider.get_financial_data(stock=stock)
        except FinancialDataProviderError as exc:
            raise self._provider_error(stock.symbol) from exc
        except Exception as exc:
            raise self._provider_error(stock.symbol) from exc

        try:
            return FinancialDataSchema.model_validate(raw_data)
        except ValidationError as exc:
            raise AppError(
                code="FINANCIAL_DATA_INVALID",
                message="Financial data provider returned invalid data",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"symbol": stock.symbol},
            ) from exc

    def _provider_error(self, symbol: str) -> AppError:
        return AppError(
            code="FINANCIAL_DATA_PROVIDER_ERROR",
            message="Financial data provider failed",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"symbol": symbol},
        )
