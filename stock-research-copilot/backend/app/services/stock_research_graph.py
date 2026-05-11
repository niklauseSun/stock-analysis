import operator
from datetime import datetime
from typing import Annotated, Any, Protocol, TypedDict
from uuid import UUID

from fastapi import status
from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.logger import get_logger
from app.prompts.stock_report_v1 import MANDATORY_DISCLAIMER
from app.prompts.stock_research_graph_v1 import (
    REQUIRED_STOCK_RESEARCH_GRAPH_SECTIONS,
    STOCK_RESEARCH_GRAPH_PROMPT_VERSION,
    render_stock_research_graph_prompt,
)
from app.providers.financial_data import FinancialDataProvider, FinancialDataProviderError
from app.repositories.stock_reports import StockReportRepository
from app.schemas.agent import (
    IntermediateStep,
    NodeError,
    StockResearchAgentResponse,
    StockResearchIntent,
)
from app.schemas.analysis import AIReportSchema
from app.schemas.announcement import AnnouncementSchema
from app.schemas.compliance import ComplianceResult
from app.schemas.financial_report import FinancialDataSchema, FinancialRatiosSchema
from app.schemas.industry_comparison import IndustryComparisonResponse
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.schemas.risk_event import RiskEventResponse
from app.schemas.stock import StockSchema
from app.services.compliance_service import ComplianceService
from app.services.financial_ratio_calculator import FinancialRatioCalculator
from app.services.stock_resolver import STOCK_ALIASES, StockResolver

try:
    from langgraph.graph import END, StateGraph
except ModuleNotFoundError:  # pragma: no cover - exercised only when local env lacks LangGraph.
    END = "__end__"

    class StateGraph:  # type: ignore[no-redef]
        """Small local fallback so tests can run before dependencies are synced."""

        def __init__(self, _state_schema) -> None:
            self._nodes = {}
            self._entry_point = None
            self._edges = {}
            self._conditional_edges = {}

        def add_node(self, name, fn) -> None:
            self._nodes[name] = fn

        def set_entry_point(self, name: str) -> None:
            self._entry_point = name

        def add_edge(self, start: str, end: str) -> None:
            self._edges[start] = end

        def add_conditional_edges(self, start: str, path, path_map: dict[str, str]) -> None:
            self._conditional_edges[start] = (path, path_map)

        def compile(self):
            return _CompiledFallbackGraph(
                nodes=self._nodes,
                entry_point=self._entry_point,
                edges=self._edges,
                conditional_edges=self._conditional_edges,
            )


class _CompiledFallbackGraph:
    def __init__(
        self,
        *,
        nodes,
        entry_point,
        edges,
        conditional_edges,
    ) -> None:
        self.nodes = nodes
        self.entry_point = entry_point
        self.edges = edges
        self.conditional_edges = conditional_edges

    def invoke(self, state: dict[str, Any]) -> dict[str, Any]:
        current = self.entry_point
        next_state = dict(state)

        while current != END:
            update = self.nodes[current](next_state)
            self._merge(next_state, update)

            if current in self.conditional_edges:
                route_fn, route_map = self.conditional_edges[current]
                current = route_map[route_fn(next_state)]
            else:
                current = self.edges[current]

        return next_state

    def _merge(self, state: dict[str, Any], update: dict[str, Any]) -> None:
        for key, value in update.items():
            if key in {"intermediate_steps", "errors"}:
                state[key] = [*state.get(key, []), *value]
            else:
                state[key] = value


logger = get_logger(__name__)


class MarketDataClient(Protocol):
    def get_market_data(self, symbol: str) -> MarketDataSchema:
        """Return validated market data for a normalized symbol."""


class NewsClient(Protocol):
    def list_news(self, symbol: str) -> list[NewsItemSchema]:
        """Return validated news metadata for a normalized symbol."""


class AnnouncementClient(Protocol):
    def list_announcements(self, symbol: str) -> list[AnnouncementSchema]:
        """Return validated announcement metadata for a normalized symbol."""


class IndustryCompareClient(Protocol):
    def compare(self, symbol: str) -> IndustryComparisonResponse:
        """Return industry comparison for a normalized symbol."""


class RiskEventClient(Protocol):
    def list_stock_risk_events(self, symbol: str) -> list[RiskEventResponse]:
        """Return detected risk events for a normalized symbol."""


class TextGenerationClient(Protocol):
    @property
    def provider(self):
        """Return the underlying provider for model audit metadata."""

    def generate_text(
        self,
        prompt: str,
        *,
        prompt_version: str,
        report_id: UUID | None = None,
    ) -> str:
        """Generate report text from a prompt."""


class StockResearchState(TypedDict, total=False):
    """LangGraph state for a stock research workflow."""

    query: str
    market: str | None
    requested_report_type: str | None
    intent: StockResearchIntent
    stock: StockSchema
    market_data: MarketDataSchema | None
    news: list[NewsItemSchema]
    announcements: list[AnnouncementSchema]
    financial_data: FinancialDataSchema | None
    financial_ratios: FinancialRatiosSchema | None
    industry_comparison: IndustryComparisonResponse | None
    risk_events: list[RiskEventResponse]
    raw_report: str
    final_report: str
    compliance_result: ComplianceResult
    intermediate_steps: Annotated[list[dict[str, Any]], operator.add]
    errors: Annotated[list[dict[str, Any]], operator.add]


class StockResearchGraph:
    """LangGraph orchestration for multi-node stock research."""

    prompt_version = STOCK_RESEARCH_GRAPH_PROMPT_VERSION

    def __init__(
        self,
        *,
        session: Session,
        stock_resolver: StockResolver,
        market_data_service: MarketDataClient,
        news_service: NewsClient,
        announcement_service: AnnouncementClient,
        financial_data_provider: FinancialDataProvider,
        industry_compare_service: IndustryCompareClient,
        risk_event_service: RiskEventClient,
        llm_service: TextGenerationClient,
        compliance_service: ComplianceService | None = None,
        ratio_calculator: FinancialRatioCalculator | None = None,
        report_repository: StockReportRepository | None = None,
    ) -> None:
        self.session = session
        self.stock_resolver = stock_resolver
        self.market_data_service = market_data_service
        self.news_service = news_service
        self.announcement_service = announcement_service
        self.financial_data_provider = financial_data_provider
        self.industry_compare_service = industry_compare_service
        self.risk_event_service = risk_event_service
        self.llm_service = llm_service
        self.compliance_service = compliance_service or ComplianceService()
        self.ratio_calculator = ratio_calculator or FinancialRatioCalculator()
        self.report_repository = report_repository or StockReportRepository(session)
        self.graph = self._compile_graph()

    def run(
        self,
        *,
        query: str,
        market: str | None = None,
        report_type: str | None = "summary",
        user_id: str | None = None,
    ) -> StockResearchAgentResponse:
        """Resolve a stock, run the graph, persist the report, and return debug state."""

        stock = self._resolve_stock(query)
        self._validate_market(stock=stock, requested_market=market)

        initial_state: StockResearchState = {
            "query": query,
            "market": market,
            "requested_report_type": report_type,
            "stock": stock,
            "news": [],
            "announcements": [],
            "risk_events": [],
            "intermediate_steps": [
                self._step(
                    "resolver",
                    "success",
                    "股票解析完成。",
                    {"symbol": stock.symbol, "name": stock.name},
                )
            ],
            "errors": [],
        }

        try:
            final_state = self.graph.invoke(initial_state)
            report = self._persist_report(
                state=final_state,
                query=query,
                user_id=user_id,
            )
            self.session.commit()
            self.session.refresh(report)
            return self._to_response(final_state, report_id=report.id, created_at=report.created_at)
        except AppError:
            self.session.rollback()
            raise
        except Exception as exc:
            self.session.rollback()
            logger.exception("StockResearchGraph failed")
            raise AppError(
                code="STOCK_RESEARCH_GRAPH_FAILED",
                message="Stock research agent failed",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                details=None,
            ) from exc

    def _compile_graph(self):
        workflow = StateGraph(StockResearchState)
        workflow.add_node("intent_node", self.intent_node)
        workflow.add_node("market_node", self.market_node)
        workflow.add_node("news_node", self.news_node)
        workflow.add_node("announcement_node", self.announcement_node)
        workflow.add_node("financial_node", self.financial_node)
        workflow.add_node("industry_node", self.industry_node)
        workflow.add_node("risk_node", self.risk_node)
        workflow.add_node("report_node", self.report_node)
        workflow.add_node("compliance_node", self.compliance_node)

        workflow.set_entry_point("intent_node")
        workflow.add_conditional_edges(
            "intent_node",
            self._route_after_intent,
            {
                "financial_node": "financial_node",
                "market_node": "market_node",
                "news_node": "news_node",
            },
        )
        workflow.add_conditional_edges(
            "market_node",
            self._route_after_market,
            {
                "news_node": "news_node",
                "industry_node": "industry_node",
            },
        )
        workflow.add_edge("news_node", "announcement_node")
        workflow.add_edge("announcement_node", "risk_node")
        workflow.add_edge("financial_node", "report_node")
        workflow.add_edge("industry_node", "report_node")
        workflow.add_edge("risk_node", "report_node")
        workflow.add_edge("report_node", "compliance_node")
        workflow.add_edge("compliance_node", END)
        return workflow.compile()

    def intent_node(self, state: StockResearchState) -> dict[str, Any]:
        intent = self._detect_intent(
            query=state["query"],
            requested_report_type=state.get("requested_report_type"),
        )
        return {
            "intent": intent,
            "intermediate_steps": [
                self._step(
                    "intent_node",
                    "success",
                    "用户问题类型识别完成。",
                    {"intent": intent},
                )
            ],
        }

    def market_node(self, state: StockResearchState) -> dict[str, Any]:
        node = "market_node"
        try:
            market_data = self.market_data_service.get_market_data(state["stock"].symbol)
            return {
                "market_data": market_data,
                "intermediate_steps": [
                    self._step(
                        node,
                        "success",
                        "行情数据获取完成。",
                        {"symbol": market_data.symbol},
                    )
                ],
            }
        except Exception as exc:
            return self._degraded(node=node, exc=exc, message="行情数据暂不可用，已降级继续。")

    def news_node(self, state: StockResearchState) -> dict[str, Any]:
        node = "news_node"
        try:
            news = self.news_service.list_news(state["stock"].symbol)
            return {
                "news": news,
                "intermediate_steps": [
                    self._step(node, "success", "新闻数据获取完成。", {"count": len(news)})
                ],
            }
        except Exception as exc:
            return {
                "news": [],
                **self._degraded(node=node, exc=exc, message="新闻数据暂不可用，已降级继续。"),
            }

    def announcement_node(self, state: StockResearchState) -> dict[str, Any]:
        node = "announcement_node"
        try:
            announcements = self.announcement_service.list_announcements(state["stock"].symbol)
            return {
                "announcements": announcements,
                "intermediate_steps": [
                    self._step(
                        node,
                        "success",
                        "公告数据获取完成。",
                        {"count": len(announcements)},
                    )
                ],
            }
        except Exception as exc:
            return {
                "announcements": [],
                **self._degraded(node=node, exc=exc, message="公告数据暂不可用，已降级继续。"),
            }

    def financial_node(self, state: StockResearchState) -> dict[str, Any]:
        node = "financial_node"
        try:
            raw_data = self.financial_data_provider.get_financial_data(stock=state["stock"])
            financial_data = FinancialDataSchema.model_validate(raw_data)
            ratios = self.ratio_calculator.calculate(financial_data)
            return {
                "financial_data": financial_data,
                "financial_ratios": ratios,
                "intermediate_steps": [
                    self._step(node, "success", "财务数据获取和指标计算完成。")
                ],
            }
        except (FinancialDataProviderError, ValidationError) as exc:
            return self._degraded(node=node, exc=exc, message="财务数据暂不可用，已降级继续。")
        except Exception as exc:
            return self._degraded(node=node, exc=exc, message="财务节点执行失败，已降级继续。")

    def industry_node(self, state: StockResearchState) -> dict[str, Any]:
        node = "industry_node"
        try:
            comparison = self.industry_compare_service.compare(state["stock"].symbol)
            return {
                "industry_comparison": comparison,
                "intermediate_steps": [
                    self._step(
                        node,
                        "success",
                        "行业对比数据获取完成。",
                        {"peerCount": len(comparison.comparison)},
                    )
                ],
            }
        except Exception as exc:
            return self._degraded(node=node, exc=exc, message="行业对比暂不可用，已降级继续。")

    def risk_node(self, state: StockResearchState) -> dict[str, Any]:
        node = "risk_node"
        try:
            risk_events = self.risk_event_service.list_stock_risk_events(state["stock"].symbol)
            return {
                "risk_events": risk_events,
                "intermediate_steps": [
                    self._step(
                        node,
                        "success",
                        "风险事件识别完成。",
                        {"count": len(risk_events)},
                    )
                ],
            }
        except Exception as exc:
            return {
                "risk_events": [],
                **self._degraded(node=node, exc=exc, message="风险事件识别失败，已降级继续。"),
            }

    def report_node(self, state: StockResearchState) -> dict[str, Any]:
        node = "report_node"
        prompt = render_stock_research_graph_prompt(
            intent=state["intent"],
            source_payload=self._source_payload(state),
            errors=state.get("errors", []),
        )
        try:
            raw_report = self.llm_service.generate_text(
                prompt,
                prompt_version=self.prompt_version,
            ).strip()
            self._validate_report_structure(raw_report)
            return {
                "raw_report": raw_report,
                "intermediate_steps": [
                    self._step(
                        node,
                        "success",
                        "综合报告生成完成。",
                        {"promptVersion": self.prompt_version},
                    )
                ],
            }
        except Exception as exc:
            fallback_report = self._fallback_report(state)
            degraded = self._degraded(
                node=node,
                exc=exc,
                message="LLM 报告生成失败，已使用保守模板降级输出。",
            )
            return {
                "raw_report": fallback_report,
                **degraded,
            }

    def compliance_node(self, state: StockResearchState) -> dict[str, Any]:
        raw_report = state.get("raw_report") or self._fallback_report(state)
        review = self.compliance_service.check_and_rewrite(raw_report)
        return {
            "final_report": review.text,
            "compliance_result": review.compliance_result,
            "intermediate_steps": [
                self._step(
                    "compliance_node",
                    "success",
                    "合规检查和免责声明归一化完成。",
                    {
                        "riskLevel": review.compliance_result.risk_level,
                        "actions": review.compliance_result.actions,
                    },
                )
            ],
        }

    def _validate_report_structure(self, report: str) -> None:
        missing_sections = [
            section
            for section in REQUIRED_STOCK_RESEARCH_GRAPH_SECTIONS
            if f"## {section}" not in report
        ]
        if missing_sections:
            raise AppError(
                code="STOCK_RESEARCH_GRAPH_REPORT_INVALID",
                message="Generated graph report is missing required sections",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"missingSections": missing_sections},
            )

    def _route_after_intent(self, state: StockResearchState) -> str:
        intent = state["intent"]
        if intent == "financial":
            return "financial_node"
        if intent == "risk":
            return "news_node"
        return "market_node"

    def _route_after_market(self, state: StockResearchState) -> str:
        if state["intent"] == "industry":
            return "industry_node"
        return "news_node"

    def _detect_intent(
        self,
        *,
        query: str,
        requested_report_type: str | None,
    ) -> StockResearchIntent:
        normalized_type = (requested_report_type or "summary").strip().lower()
        if normalized_type in {"financial", "risk", "industry", "daily"}:
            return normalized_type  # type: ignore[return-value]

        normalized_query = query.casefold()
        keyword_map: tuple[tuple[StockResearchIntent, tuple[str, ...]], ...] = (
            ("financial", ("财报", "财务", "利润", "营收", "现金流", "financial")),
            ("risk", ("风险", "减持", "监管", "处罚", "诉讼", "risk")),
            ("industry", ("行业", "同行", "对比", "peer", "industry")),
            ("daily", ("日报", "今日", "daily")),
        )
        for intent, keywords in keyword_map:
            if any(keyword in normalized_query for keyword in keywords):
                return intent
        return "summary"

    def _resolve_stock(self, query: str) -> StockSchema:
        try:
            return self.stock_resolver.resolve(query)
        except AppError as original_error:
            stock = self._resolve_embedded_stock(query)
            if stock is not None:
                return stock
            raise original_error

    def _resolve_embedded_stock(self, query: str) -> StockSchema | None:
        normalized_query = query.strip().upper()
        query_text = query.casefold()

        for stock in self.stock_resolver.stock_universe:
            candidates = {
                stock.symbol,
                stock.symbol.split(".", maxsplit=1)[0],
                stock.name,
                *STOCK_ALIASES.get(stock.symbol, ()),
            }
            if any(
                candidate
                and (
                    candidate.upper() in normalized_query
                    or candidate.casefold() in query_text
                )
                for candidate in candidates
            ):
                return stock
        return None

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

    def _persist_report(
        self,
        *,
        state: StockResearchState,
        query: str,
        user_id: str | None,
    ):
        return self.report_repository.create(
            user_id=user_id,
            symbol=state["stock"].symbol,
            report_type=state["intent"],
            input_query=query,
            market_data=self._dump_model(state.get("market_data")) or {},
            news=self._dump_model_list(state.get("news", [])),
            announcements=self._dump_model_list(state.get("announcements", [])),
            ai_report={
                "content": state["final_report"],
                "format": "markdown",
                "intent": state["intent"],
                "financial_data": self._dump_model(state.get("financial_data")),
                "financial_ratios": self._dump_model(state.get("financial_ratios")),
                "industry_comparison": self._dump_model(state.get("industry_comparison")),
                "risk_events": self._dump_model_list(state.get("risk_events", [])),
                "intermediate_steps": state.get("intermediate_steps", []),
                "errors": state.get("errors", []),
            },
            compliance_result=state["compliance_result"].model_dump(mode="json"),
            model_name=self.llm_service.provider.model_name,
            prompt_version=self.prompt_version,
        )

    def _to_response(
        self,
        state: StockResearchState,
        *,
        report_id: UUID | None,
        created_at: datetime,
    ) -> StockResearchAgentResponse:
        return StockResearchAgentResponse(
            report_id=report_id,
            intent=state["intent"],
            stock=state["stock"],
            market_data=state.get("market_data"),
            news=state.get("news", []),
            announcements=state.get("announcements", []),
            financial_data=state.get("financial_data"),
            financial_ratios=state.get("financial_ratios"),
            industry_comparison=state.get("industry_comparison"),
            risk_events=state.get("risk_events", []),
            ai_report=AIReportSchema(content=state["final_report"]),
            compliance_result=state["compliance_result"],
            intermediate_steps=[
                IntermediateStep.model_validate(step)
                for step in state.get("intermediate_steps", [])
            ],
            errors=[NodeError.model_validate(error) for error in state.get("errors", [])],
            created_at=created_at,
        )

    def _source_payload(self, state: StockResearchState) -> dict[str, Any]:
        return {
            "stock": self._dump_model(state["stock"]),
            "intent": state["intent"],
            "market_data": self._dump_model(state.get("market_data")),
            "news": self._dump_model_list(state.get("news", [])),
            "announcements": self._dump_model_list(state.get("announcements", [])),
            "financial_data": self._dump_model(state.get("financial_data")),
            "financial_ratios": self._dump_model(state.get("financial_ratios")),
            "industry_comparison": self._dump_model(state.get("industry_comparison")),
            "risk_events": self._dump_model_list(state.get("risk_events", [])),
            "intermediate_steps": state.get("intermediate_steps", []),
        }

    def _fallback_report(self, state: StockResearchState) -> str:
        stock = state["stock"]
        sections = {
            "核心摘要": f"{stock.name}（{stock.symbol}）的部分研究节点数据暂不完整。",
            "行情与数据状态": (
                "行情、新闻、公告、财务或行业数据以已获取节点为准；"
                "缺失节点需继续补充。"
            ),
            "新闻与公告观察": (
                "若新闻或公告为空，仅能说明当前输入数据不足，"
                "不能据此推断公司基本面变化。"
            ),
            "财务与行业观察": "财务和行业对比仅基于已提供的结构化数据，不补充未核验内容。",
            "风险事件与不确定性": (
                "风险事件仅作为线索，需要结合公告原文、监管披露和后续经营数据核验。"
            ),
            "后续关注事项": (
                "建议继续关注公开披露、财报口径、行业政策、数据更新时间和信息来源一致性。"
            ),
            "风险提示": MANDATORY_DISCLAIMER,
        }
        return "\n\n".join(
            f"## {section}\n{sections[section]}"
            for section in REQUIRED_STOCK_RESEARCH_GRAPH_SECTIONS
        )

    def _degraded(self, *, node: str, exc: Exception, message: str) -> dict[str, Any]:
        error = self._node_error(node=node, exc=exc)
        return {
            "intermediate_steps": [
                self._step(
                    node,
                    "degraded",
                    message,
                    {"code": error["code"]},
                )
            ],
            "errors": [error],
        }

    def _node_error(self, *, node: str, exc: Exception) -> dict[str, Any]:
        if isinstance(exc, AppError):
            return {
                "node": node,
                "code": exc.code,
                "message": exc.message,
                "details": jsonable_encoder(exc.details),
            }
        return {
            "node": node,
            "code": f"{node.upper()}_FAILED",
            "message": "Node execution failed",
            "details": None,
        }

    def _step(
        self,
        node: str,
        status_value: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "node": node,
            "status": status_value,
            "message": message,
            "details": details or {},
        }

    def _dump_model(self, value) -> dict[str, Any] | None:
        if value is None:
            return None
        if hasattr(value, "model_dump"):
            return value.model_dump(mode="json")
        return jsonable_encoder(value)

    def _dump_model_list(self, values) -> list[dict[str, Any]]:
        return [self._dump_model(value) or {} for value in values]
