import re
from time import perf_counter
from typing import Protocol

from fastapi import status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.logger import get_logger
from app.prompts.stock_report_v1 import REQUIRED_REPORT_SECTIONS
from app.repositories.query_logs import QueryLogRepository
from app.repositories.stock_reports import StockReportRepository
from app.repositories.user_profiles import UserProfileRepository
from app.schemas.analysis import AIReportSchema, StockAnalysisResponse
from app.schemas.announcement import AnnouncementSchema
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.schemas.stock import StockSchema
from app.services.compliance_service import ComplianceService
from app.services.prompt_builder import PromptBuilder
from app.services.stock_resolver import StockResolver
from app.services.user_profile_service import UserProfileService
from app.services.watchlist_service import MOCK_USER_ID

logger = get_logger(__name__)
_LOG_BEARER_TOKEN_RE = re.compile(r"Bearer\s+[A-Za-z0-9._\-]+", re.IGNORECASE)
_LOG_COMMON_API_KEY_RE = re.compile(r"\b(sk-[A-Za-z0-9._\-]+)\b")
_LOG_KEY_VALUE_RE = re.compile(
    r"((?:api[_-]?key|token|authorization)\s*[:=]\s*)['\"]?[^'\"\s,]+",
    re.IGNORECASE,
)


class MarketDataClient(Protocol):
    def get_market_data(self, symbol: str) -> MarketDataSchema:
        """Return validated market data for a normalized symbol."""


class NewsClient(Protocol):
    def list_news(self, symbol: str) -> list[NewsItemSchema]:
        """Return validated news metadata for a normalized symbol."""


class AnnouncementClient(Protocol):
    def list_announcements(self, symbol: str) -> list[AnnouncementSchema]:
        """Return validated announcement metadata for a normalized symbol."""


class TextGenerationClient(Protocol):
    @property
    def provider(self):
        """Return the underlying provider for model audit metadata."""

    def generate_text(self, prompt: str, *, prompt_version: str, report_id=None) -> str:
        """Generate report text from a prompt."""


class StockAnalysisService:
    """Orchestrate the first-stage stock analysis workflow."""

    def __init__(
        self,
        *,
        session: Session,
        stock_resolver: StockResolver,
        market_data_service: MarketDataClient,
        news_service: NewsClient,
        announcement_service: AnnouncementClient,
        llm_service: TextGenerationClient,
        prompt_builder: PromptBuilder | None = None,
        compliance_service: ComplianceService | None = None,
        report_repository: StockReportRepository | None = None,
        query_log_repository: QueryLogRepository | None = None,
        user_profile_service: UserProfileService | None = None,
    ) -> None:
        self.session = session
        self.stock_resolver = stock_resolver
        self.market_data_service = market_data_service
        self.news_service = news_service
        self.announcement_service = announcement_service
        self.llm_service = llm_service
        self.prompt_builder = prompt_builder or PromptBuilder()
        self.compliance_service = compliance_service or ComplianceService()
        self.report_repository = report_repository or StockReportRepository(session)
        self.query_log_repository = query_log_repository or QueryLogRepository(session)
        self.user_profile_service = user_profile_service or UserProfileService(
            repository=UserProfileRepository(session),
        )

    def analyze(
        self,
        *,
        query: str,
        market: str | None = None,
        report_type: str = "summary",
        user_id: str | None = None,
    ) -> StockAnalysisResponse:
        """Run stock resolution, data fetches, LLM generation, compliance, and persistence."""

        started_at = perf_counter()
        stock: StockSchema | None = None
        source_warnings: list[str] = []

        try:
            stock = self.stock_resolver.resolve(query)
            self._validate_market(stock=stock, requested_market=market)

            market_data = self._get_market_data(stock)
            news = self._get_news(stock, source_warnings)
            announcements = self._get_announcements(stock, source_warnings)
            user_profile = self.user_profile_service.get_profile(user_id=user_id or MOCK_USER_ID)

            prompt = self.prompt_builder.build_stock_report_prompt(
                stock=stock,
                market_data=market_data,
                news=news,
                announcements=announcements,
                user_profile=user_profile,
            )
            raw_report = self.llm_service.generate_text(
                prompt,
                prompt_version=self.prompt_builder.prompt_version,
            )
            self._validate_report_structure(raw_report)
            compliance_review = self.compliance_service.check_and_rewrite(raw_report)

            report = self.report_repository.create(
                user_id=user_id,
                symbol=stock.symbol,
                report_type=report_type,
                input_query=query,
                market_data=market_data.model_dump(mode="json"),
                news=[item.model_dump(mode="json") for item in news],
                announcements=[item.model_dump(mode="json") for item in announcements],
                ai_report={
                    "content": compliance_review.text,
                    "format": "markdown",
                },
                compliance_result=compliance_review.compliance_result.model_dump(mode="json"),
                model_name=self.llm_service.provider.model_name,
                prompt_version=self.prompt_builder.prompt_version,
            )
            self._record_query_log(
                query=query,
                symbol=stock.symbol,
                status="PARTIAL_SUCCESS" if source_warnings else "SUCCESS",
                latency_ms=self._elapsed_ms(started_at),
                user_id=user_id,
                error_message="; ".join(source_warnings) or None,
            )
            self.session.commit()
            self.session.refresh(report)

            return StockAnalysisResponse(
                report_id=report.id,
                stock=stock,
                market_data=market_data,
                news=news,
                announcements=announcements,
                ai_report=AIReportSchema(content=compliance_review.text),
                compliance_result=compliance_review.compliance_result,
                created_at=report.created_at,
            )
        except AppError as exc:
            self.session.rollback()
            self._record_query_log_for_error(
                query=query,
                symbol=stock.symbol if stock is not None else "UNKNOWN",
                started_at=started_at,
                user_id=user_id,
                exc=exc,
            )
            raise
        except Exception as exc:
            self.session.rollback()
            app_error = AppError(
                code="STOCK_ANALYSIS_FAILED",
                message="Stock analysis failed",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                details=None,
            )
            self._record_query_log_for_error(
                query=query,
                symbol=stock.symbol if stock is not None else "UNKNOWN",
                started_at=started_at,
                user_id=user_id,
                exc=app_error,
            )
            raise app_error from exc

    def _validate_market(self, *, stock: StockSchema, requested_market: str | None) -> None:
        if requested_market is None:
            return

        normalized_market = requested_market.strip().upper()
        if normalized_market and normalized_market != stock.market:
            raise AppError(
                code="STOCK_MARKET_MISMATCH",
                message="Resolved stock does not match requested market",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                details={
                    "queryMarket": normalized_market,
                    "resolvedMarket": stock.market,
                    "symbol": stock.symbol,
                },
            )

    def _get_market_data(self, stock: StockSchema) -> MarketDataSchema:
        try:
            return self.market_data_service.get_market_data(stock.symbol)
        except AppError:
            raise
        except Exception as exc:
            raise AppError(
                code="MARKET_DATA_PROVIDER_ERROR",
                message="Market data provider failed",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"symbol": stock.symbol},
            ) from exc

    def _get_news(self, stock: StockSchema, source_warnings: list[str]) -> list[NewsItemSchema]:
        try:
            return self.news_service.list_news(stock.symbol)
        except AppError as exc:
            self._append_source_warning(source_warnings, exc)
            return []
        except Exception:
            warning = "NEWS_PROVIDER_ERROR: News provider failed"
            source_warnings.append(warning)
            logger.warning("%s for %s", warning, stock.symbol)
            return []

    def _get_announcements(
        self,
        stock: StockSchema,
        source_warnings: list[str],
    ) -> list[AnnouncementSchema]:
        try:
            return self.announcement_service.list_announcements(stock.symbol)
        except AppError as exc:
            self._append_source_warning(source_warnings, exc)
            return []
        except Exception:
            warning = "ANNOUNCEMENT_PROVIDER_ERROR: Announcement provider failed"
            source_warnings.append(warning)
            logger.warning("%s for %s", warning, stock.symbol)
            return []

    def _append_source_warning(self, source_warnings: list[str], exc: AppError) -> None:
        source_warnings.append(f"{exc.code}: {exc.message}")

    def _validate_report_structure(self, report: str) -> None:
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

    def _record_query_log(
        self,
        *,
        query: str,
        symbol: str,
        status: str,
        latency_ms: int,
        user_id: str | None,
        error_message: str | None,
    ) -> None:
        self.query_log_repository.create(
            query=self._sanitize_log_text(query),
            symbol=symbol,
            status=status,
            latency_ms=latency_ms,
            user_id=user_id,
            error_message=self._sanitize_log_text(error_message) if error_message else None,
        )

    def _record_query_log_for_error(
        self,
        *,
        query: str,
        symbol: str,
        started_at: float,
        user_id: str | None,
        exc: AppError,
    ) -> None:
        try:
            self._record_query_log(
                query=query,
                symbol=symbol,
                status="ERROR",
                latency_ms=self._elapsed_ms(started_at),
                user_id=user_id,
                error_message=f"{exc.code}: {exc.message}",
            )
            self.session.commit()
        except Exception:
            self.session.rollback()
            logger.exception("Failed to persist query log for failed stock analysis")

    def _elapsed_ms(self, started_at: float) -> int:
        return max(0, round((perf_counter() - started_at) * 1000))

    def _sanitize_log_text(self, value: str) -> str:
        sanitized = _LOG_BEARER_TOKEN_RE.sub("Bearer [REDACTED]", value)
        sanitized = _LOG_COMMON_API_KEY_RE.sub("[REDACTED]", sanitized)
        return _LOG_KEY_VALUE_RE.sub(r"\1[REDACTED]", sanitized)
