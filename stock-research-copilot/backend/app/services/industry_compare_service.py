from datetime import UTC, datetime

from fastapi import status
from pydantic import ValidationError

from app.core.errors import AppError
from app.providers.peer_stocks import PeerStockProvider, PeerStockProviderError
from app.schemas.analysis import AIReportSchema
from app.schemas.industry_comparison import (
    IndustryComparisonItem,
    IndustryComparisonResponse,
)
from app.schemas.stock import StockSchema
from app.services.compliance_service import ComplianceService
from app.services.industry_compare_report_generator import IndustryCompareReportGenerator
from app.services.stock_resolver import StockResolver


class IndustryCompareService:
    """Build a conservative industry peer comparison for one stock."""

    def __init__(
        self,
        *,
        stock_resolver: StockResolver,
        peer_stock_provider: PeerStockProvider,
        report_generator: IndustryCompareReportGenerator | None = None,
        compliance_service: ComplianceService | None = None,
    ) -> None:
        self.stock_resolver = stock_resolver
        self.peer_stock_provider = peer_stock_provider
        self.report_generator = report_generator or IndustryCompareReportGenerator()
        self.compliance_service = compliance_service or ComplianceService()

    def compare(self, symbol: str) -> IndustryComparisonResponse:
        stock = self.stock_resolver.resolve(symbol)
        comparison = self._get_comparison(stock=stock)
        industry = self._target_item(stock.symbol, comparison).industry
        raw_summary = self.report_generator.generate(
            stock=stock,
            industry=industry,
            comparison=comparison,
        )
        compliance_review = self.compliance_service.check_and_rewrite(raw_summary)

        return IndustryComparisonResponse(
            stock=stock,
            industry=industry,
            comparison=comparison,
            ai_summary=AIReportSchema(content=compliance_review.text),
            compliance_result=compliance_review.compliance_result,
            generated_at=datetime.now(UTC),
        )

    def _get_comparison(self, *, stock: StockSchema) -> list[IndustryComparisonItem]:
        try:
            raw_items = self.peer_stock_provider.get_peers(stock=stock)
        except PeerStockProviderError as exc:
            raise AppError(
                code="PEER_STOCKS_NOT_FOUND",
                message="No peer stock data found for this symbol",
                status_code=status.HTTP_404_NOT_FOUND,
                details={"symbol": stock.symbol},
            ) from exc
        except Exception as exc:
            raise AppError(
                code="PEER_STOCK_PROVIDER_ERROR",
                message="Peer stock provider failed",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"symbol": stock.symbol},
            ) from exc

        try:
            comparison = [IndustryComparisonItem.model_validate(item) for item in raw_items]
        except ValidationError as exc:
            raise AppError(
                code="PEER_STOCK_DATA_INVALID",
                message="Peer stock provider returned invalid data",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"symbol": stock.symbol},
            ) from exc

        if not comparison:
            raise AppError(
                code="PEER_STOCKS_NOT_FOUND",
                message="No peer stock data found for this symbol",
                status_code=status.HTTP_404_NOT_FOUND,
                details={"symbol": stock.symbol},
            )

        normalized_items = [
            item.model_copy(update={"is_target": item.stock.symbol == stock.symbol})
            for item in comparison
        ]
        if not any(item.is_target for item in normalized_items):
            raise AppError(
                code="PEER_STOCK_DATA_INVALID",
                message="Peer stock data does not include target stock",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"symbol": stock.symbol},
            )

        return sorted(normalized_items, key=lambda item: not item.is_target)

    def _target_item(
        self,
        stock_symbol: str,
        comparison: list[IndustryComparisonItem],
    ) -> IndustryComparisonItem:
        return next(item for item in comparison if item.stock.symbol == stock_symbol)
