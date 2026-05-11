import json
from datetime import date, datetime
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from fastapi import status
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.logger import get_logger
from app.models import DailyReport, WatchlistItem
from app.prompts.daily_report_v1 import (
    FORBIDDEN_DAILY_REPORT_TERMS,
    REQUIRED_DAILY_REPORT_SECTIONS,
    render_daily_report_prompt,
)
from app.repositories.daily_reports import DailyReportRepository
from app.repositories.watchlist import WatchlistRepository
from app.schemas.announcement import AnnouncementSchema
from app.schemas.daily_report import DailyReportContent, DailyReportResponse
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.schemas.stock import StockSchema
from app.services.daily_report_generator import DailyReportGenerator
from app.services.stock_resolver import StockResolver
from app.services.watchlist_service import MOCK_USER_ID

logger = get_logger(__name__)
APP_TIMEZONE = ZoneInfo("Asia/Shanghai")


class MarketDataClient(Protocol):
    def get_market_data(self, symbol: str) -> MarketDataSchema:
        """Return validated market data for a normalized symbol."""


class NewsClient(Protocol):
    def list_news(self, symbol: str) -> list[NewsItemSchema]:
        """Return validated news metadata for a normalized symbol."""


class AnnouncementClient(Protocol):
    def list_announcements(self, symbol: str) -> list[AnnouncementSchema]:
        """Return validated announcement metadata for a normalized symbol."""


class DailyReportService:
    """Orchestrate daily report generation from current watchlist items."""

    def __init__(
        self,
        *,
        session: Session,
        stock_resolver: StockResolver,
        market_data_service: MarketDataClient,
        news_service: NewsClient,
        announcement_service: AnnouncementClient,
        generator: DailyReportGenerator,
        watchlist_repository: WatchlistRepository | None = None,
        daily_report_repository: DailyReportRepository | None = None,
    ) -> None:
        self.session = session
        self.stock_resolver = stock_resolver
        self.market_data_service = market_data_service
        self.news_service = news_service
        self.announcement_service = announcement_service
        self.generator = generator
        self.watchlist_repository = watchlist_repository or WatchlistRepository(session)
        self.daily_report_repository = daily_report_repository or DailyReportRepository(session)

    def generate(
        self,
        *,
        user_id: str = MOCK_USER_ID,
        report_date: date | None = None,
    ) -> DailyReportResponse:
        target_date = report_date or self._today()
        watchlist_items = self.watchlist_repository.list_by_user(user_id)
        if not watchlist_items:
            raise AppError(
                code="WATCHLIST_EMPTY",
                message="自选股为空，请先添加自选股后再生成日报。",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                details={"userId": user_id},
            )

        try:
            payload, source_warnings = self._build_source_payload(
                items=watchlist_items,
                report_date=target_date,
            )
            prompt = self._build_prompt(payload)
            compliance_review = self.generator.generate(prompt)
            report = self.daily_report_repository.create(
                user_id=user_id,
                report_date=target_date,
                content={
                    "content": compliance_review.text,
                    "format": "markdown",
                    "sections": REQUIRED_DAILY_REPORT_SECTIONS,
                    "stock_count": len(payload["watchlist"]),
                    "source_warnings": source_warnings,
                    "compliance_result": compliance_review.compliance_result.model_dump(
                        mode="json",
                    ),
                },
                model_name=self.generator.model_name,
            )
            self.session.commit()
            self.session.refresh(report)
            return self._to_response(report)
        except AppError:
            self.session.rollback()
            raise
        except Exception as exc:
            self.session.rollback()
            raise AppError(
                code="DAILY_REPORT_GENERATION_FAILED",
                message="Daily report generation failed",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                details={"userId": user_id},
            ) from exc

    def get_latest(self, *, user_id: str = MOCK_USER_ID) -> DailyReportResponse:
        report = self.daily_report_repository.get_latest_by_user(user_id)
        if report is None:
            raise self._not_found()
        return self._to_response(report)

    def get_by_date(
        self,
        *,
        report_date: date,
        user_id: str = MOCK_USER_ID,
    ) -> DailyReportResponse:
        report = self.daily_report_repository.get_by_user_date(
            user_id=user_id,
            report_date=report_date,
        )
        if report is None:
            raise self._not_found()
        return self._to_response(report)

    def _build_source_payload(
        self,
        *,
        items: list[WatchlistItem],
        report_date: date,
    ) -> tuple[dict[str, Any], list[str]]:
        source_warnings: list[str] = []
        snapshots: list[dict[str, Any]] = []

        for item in items:
            try:
                stock = self.stock_resolver.resolve(item.symbol)
            except AppError as exc:
                source_warnings.append(f"{item.symbol}: {exc.code}: {exc.message}")
                continue

            market_data = self._get_market_data(stock, source_warnings)
            news = self._get_news(stock, source_warnings)
            announcements = self._get_announcements(stock, source_warnings)

            snapshots.append(
                {
                    "stock": self._model_to_jsonable(stock),
                    "group_name": item.group_name,
                    "note": item.note,
                    "market_data": self._model_to_jsonable(market_data)
                    if market_data is not None
                    else None,
                    "news": [self._model_to_jsonable(news_item) for news_item in news],
                    "announcements": [
                        self._model_to_jsonable(announcement)
                        for announcement in announcements
                    ],
                }
            )

        if not snapshots:
            raise AppError(
                code="WATCHLIST_SOURCE_UNAVAILABLE",
                message="自选股数据暂时不可用，请稍后重试。",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"warnings": source_warnings},
            )

        rankings = self._rank_by_change_percent(snapshots)
        payload = {
            "report_date": report_date.isoformat(),
            "data_scope": "仅基于当前用户自选股及其公开行情、新闻、公告快照。",
            "watchlist_count": len(items),
            "stocks_with_market_data": len(rankings),
            "market_overview": self._build_market_overview(rankings),
            "rankings": rankings,
            "unusual_stocks": self._find_unusual_stocks(rankings),
            "watchlist": snapshots,
            "source_warnings": source_warnings,
        }
        return payload, source_warnings

    def _get_market_data(
        self,
        stock: StockSchema,
        source_warnings: list[str],
    ) -> MarketDataSchema | None:
        try:
            return self.market_data_service.get_market_data(stock.symbol)
        except AppError as exc:
            source_warnings.append(f"{stock.symbol}: {exc.code}: {exc.message}")
            return None
        except Exception:
            logger.warning("Market data fetch failed for %s", stock.symbol)
            source_warnings.append(f"{stock.symbol}: MARKET_DATA_PROVIDER_ERROR")
            return None

    def _get_news(
        self,
        stock: StockSchema,
        source_warnings: list[str],
    ) -> list[NewsItemSchema]:
        try:
            return self.news_service.list_news(stock.symbol)
        except AppError as exc:
            source_warnings.append(f"{stock.symbol}: {exc.code}: {exc.message}")
            return []
        except Exception:
            logger.warning("News fetch failed for %s", stock.symbol)
            source_warnings.append(f"{stock.symbol}: NEWS_PROVIDER_ERROR")
            return []

    def _get_announcements(
        self,
        stock: StockSchema,
        source_warnings: list[str],
    ) -> list[AnnouncementSchema]:
        try:
            return self.announcement_service.list_announcements(stock.symbol)
        except AppError as exc:
            source_warnings.append(f"{stock.symbol}: {exc.code}: {exc.message}")
            return []
        except Exception:
            logger.warning("Announcement fetch failed for %s", stock.symbol)
            source_warnings.append(f"{stock.symbol}: ANNOUNCEMENT_PROVIDER_ERROR")
            return []

    def _build_prompt(self, payload: dict[str, Any]) -> str:
        source_json = json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        required_headings = "\n".join(
            f"## {section}" for section in REQUIRED_DAILY_REPORT_SECTIONS
        )
        forbidden_terms = "、".join(f"“{term}”" for term in FORBIDDEN_DAILY_REPORT_TERMS)
        return render_daily_report_prompt(
            required_headings=required_headings,
            forbidden_terms=forbidden_terms,
            source_json=source_json,
        )

    def _rank_by_change_percent(self, snapshots: list[dict[str, Any]]) -> list[dict[str, Any]]:
        ranking: list[dict[str, Any]] = []
        for snapshot in snapshots:
            market_data = snapshot.get("market_data")
            if market_data is None:
                continue
            stock = snapshot["stock"]
            ranking.append(
                {
                    "symbol": stock["symbol"],
                    "name": stock["name"],
                    "price": market_data["price"],
                    "change_percent": market_data["change_percent"],
                    "change": market_data["change"],
                    "industry": market_data["industry"],
                    "as_of": market_data["as_of"],
                }
            )
        return sorted(ranking, key=lambda item: item["change_percent"], reverse=True)

    def _build_market_overview(self, rankings: list[dict[str, Any]]) -> dict[str, Any]:
        if not rankings:
            return {
                "summary": "自选股行情数据不足，无法形成样本概览。",
                "average_change_percent": None,
                "rising_count": 0,
                "falling_count": 0,
                "flat_count": 0,
            }

        rising_count = sum(1 for item in rankings if item["change_percent"] > 0)
        falling_count = sum(1 for item in rankings if item["change_percent"] < 0)
        average_change_percent = round(
            sum(item["change_percent"] for item in rankings) / len(rankings),
            2,
        )
        return {
            "summary": "以下统计仅反映当前自选股样本，不代表全市场。",
            "average_change_percent": average_change_percent,
            "rising_count": rising_count,
            "falling_count": falling_count,
            "flat_count": len(rankings) - rising_count - falling_count,
        }

    def _find_unusual_stocks(self, rankings: list[dict[str, Any]]) -> list[dict[str, Any]]:
        unusual = [
            {
                **item,
                "reason": "涨跌幅绝对值达到或超过 3%，需要结合新闻和公告进一步核验。",
            }
            for item in rankings
            if abs(item["change_percent"]) >= 3
        ]
        return unusual[:5]

    def _model_to_jsonable(self, model: BaseModel) -> dict[str, Any]:
        return model.model_dump(mode="json")

    def _to_response(self, report: DailyReport) -> DailyReportResponse:
        try:
            content = DailyReportContent.model_validate(report.content)
        except ValidationError as exc:
            raise AppError(
                code="DAILY_REPORT_CONTENT_INVALID",
                message="Saved daily report content is invalid",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                details={"reportId": str(report.id)},
            ) from exc

        return DailyReportResponse(
            id=report.id,
            user_id=report.user_id,
            report_date=report.report_date,
            content=content,
            model_name=report.model_name,
            created_at=report.created_at,
        )

    def _not_found(self) -> AppError:
        return AppError(
            code="DAILY_REPORT_NOT_FOUND",
            message="暂无对应日期的自选股日报。",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    def _today(self) -> date:
        return datetime.now(APP_TIMEZONE).date()
