from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models import TradeRecord
from app.prompts.stock_report_v1 import MANDATORY_DISCLAIMER
from app.repositories.trades import TradeRecordRepository
from app.schemas.analysis import AIReportSchema
from app.schemas.trade import (
    BehaviorSignal,
    ConcentrationItem,
    TradeReviewMetrics,
    TradeReviewResponse,
)
from app.services.watchlist_service import MOCK_USER_ID

INDUSTRY_BY_SYMBOL = {
    "002594.SZ": "汽车整车",
    "600519.SH": "白酒",
    "NVDA": "Semiconductors",
    "0700.HK": "互联网服务",
}


@dataclass
class PositionLot:
    quantity: float
    unit_cost: float
    traded_at: datetime


class TradeReviewService:
    """Generate behavior-focused trade review metrics and report."""

    def __init__(
        self,
        *,
        session: Session,
        repository: TradeRecordRepository | None = None,
    ) -> None:
        self.session = session
        self.repository = repository or TradeRecordRepository(session)

    def review(self, *, user_id: str = MOCK_USER_ID) -> TradeReviewResponse:
        records = self.repository.list_by_user_chronological(user_id)
        metrics = self._build_metrics(records)
        return TradeReviewResponse(
            user_id=user_id,
            metrics=metrics,
            ai_report=AIReportSchema(content=self._build_report(metrics)),
            generated_at=datetime.now(UTC),
        )

    def _build_metrics(self, records: list[TradeRecord]) -> TradeReviewMetrics:
        realized_pnl, win_rate, average_holding_days = self._realized_pnl(records)
        buy_values = self._buy_values(records)
        total_invested = round(sum(buy_values.values()), 2)

        return TradeReviewMetrics(
            total_trades=len(records),
            total_invested=total_invested,
            realized_pnl=round(realized_pnl, 2),
            win_rate=win_rate,
            average_holding_days=average_holding_days,
            industry_concentration=self._industry_concentration(buy_values),
            symbol_concentration=self._symbol_concentration(buy_values),
            frequent_trading=self._frequent_trading_signal(records),
            chase_up_sell_down=BehaviorSignal(
                status="placeholder",
                detected=False,
                message="追涨杀跌识别将在接入历史行情后实现，当前仅保留占位提示。",
            ),
            loss_averaging=BehaviorSignal(
                status="placeholder",
                detected=False,
                message="亏损补仓识别将在接入持仓成本和行情路径后实现，当前仅保留占位提示。",
            ),
        )

    def _realized_pnl(
        self,
        records: list[TradeRecord],
    ) -> tuple[float, float | None, float | None]:
        lots_by_symbol: dict[str, deque[PositionLot]] = defaultdict(deque)
        realized_pnl = 0.0
        sell_outcomes: list[float] = []
        holding_days: list[float] = []

        for record in records:
            price = float(record.price)
            quantity = float(record.quantity)
            fee = float(record.fee)

            if record.side == "buy":
                unit_cost = (price * quantity + fee) / quantity
                lots_by_symbol[record.symbol].append(
                    PositionLot(
                        quantity=quantity,
                        unit_cost=unit_cost,
                        traded_at=record.traded_at,
                    )
                )
                continue

            remaining_quantity = quantity
            sell_pnl = 0.0
            matched_quantity = 0.0
            while remaining_quantity > 0 and lots_by_symbol[record.symbol]:
                lot = lots_by_symbol[record.symbol][0]
                matched = min(remaining_quantity, lot.quantity)
                fee_allocated = fee * (matched / quantity)
                proceeds = price * matched - fee_allocated
                cost = lot.unit_cost * matched
                pnl = proceeds - cost
                sell_pnl += pnl
                realized_pnl += pnl
                matched_quantity += matched

                holding_delta = record.traded_at - lot.traded_at
                holding_days.append(round(holding_delta.total_seconds() / 86_400, 2))

                lot.quantity -= matched
                remaining_quantity -= matched
                if lot.quantity <= 0:
                    lots_by_symbol[record.symbol].popleft()

            if matched_quantity > 0:
                sell_outcomes.append(sell_pnl)

        win_rate = None
        if sell_outcomes:
            win_rate = round(sum(1 for pnl in sell_outcomes if pnl > 0) / len(sell_outcomes), 4)

        average_holding_days = None
        if holding_days:
            average_holding_days = round(sum(holding_days) / len(holding_days), 2)

        return realized_pnl, win_rate, average_holding_days

    def _buy_values(self, records: list[TradeRecord]) -> dict[str, float]:
        values: dict[str, float] = defaultdict(float)
        for record in records:
            if record.side != "buy":
                continue
            trade_value = float(record.price) * float(record.quantity) + float(record.fee)
            values[record.symbol] += trade_value
        return dict(values)

    def _industry_concentration(self, buy_values: dict[str, float]) -> list[ConcentrationItem]:
        industry_values: dict[str, float] = defaultdict(float)
        for symbol, value in buy_values.items():
            industry_values[INDUSTRY_BY_SYMBOL.get(symbol, "未知行业")] += value
        return self._concentration_items(industry_values)

    def _symbol_concentration(self, buy_values: dict[str, float]) -> list[ConcentrationItem]:
        return self._concentration_items(buy_values)

    def _concentration_items(self, values: dict[str, float]) -> list[ConcentrationItem]:
        total_value = sum(values.values())
        if total_value <= 0:
            return []
        return [
            ConcentrationItem(
                name=name,
                value=round(value, 2),
                ratio=round(value / total_value, 4),
            )
            for name, value in sorted(values.items(), key=lambda item: item[1], reverse=True)
        ]

    def _frequent_trading_signal(self, records: list[TradeRecord]) -> BehaviorSignal:
        if len(records) < 5:
            return BehaviorSignal(
                status="not_detected",
                detected=False,
                message="交易样本较少，暂未识别到频繁交易特征。",
            )

        traded_days = sorted({record.traded_at.date() for record in records})
        active_span_days = max(1, (traded_days[-1] - traded_days[0]).days + 1)
        trades_per_week = len(records) / active_span_days * 7
        detected = len(records) >= 20 or trades_per_week >= 5

        if detected:
            return BehaviorSignal(
                status="detected",
                detected=True,
                message="交易频率较高，建议复盘每次交易是否有明确研究依据和退出条件。",
            )

        return BehaviorSignal(
            status="not_detected",
            detected=False,
            message="当前样本未达到频繁交易阈值，但仍建议记录每次交易理由。",
        )

    def _build_report(self, metrics: TradeReviewMetrics) -> str:
        return "\n\n".join(
            [
                "## 整体交易表现\n"
                f"共记录 {metrics.total_trades} 笔交易，总投入为 {metrics.total_invested:.2f}，"
                f"已实现盈亏为 {metrics.realized_pnl:.2f}。"
                f"胜率为 {self._format_rate(metrics.win_rate)}，"
                f"平均持仓时间为 {self._format_days(metrics.average_holding_days)}。",
                "## 盈利来源分析\n"
                "盈利来源仅基于已平仓或部分平仓交易的已实现盈亏统计。"
                "需要结合交易理由、持仓周期和市场环境继续复盘。",
                "## 亏损来源分析\n"
                "亏损交易应重点回看建仓依据、退出纪律、仓位大小和信息变化。"
                "本报告不评价具体股票选择，只复盘行为模式。",
                "## 行业和个股集中度\n"
                f"行业集中度最高项：{self._top_concentration(metrics.industry_concentration)}。"
                f"单票集中度最高项：{self._top_concentration(metrics.symbol_concentration)}。",
                "## 交易行为问题\n"
                f"- 频繁交易识别：{metrics.frequent_trading.message}\n"
                f"- 追涨杀跌识别：{metrics.chase_up_sell_down.message}\n"
                f"- 亏损补仓识别：{metrics.loss_averaging.message}",
                "## 可改进方向\n"
                "- 每笔交易记录事前假设、触发因素和复盘结论。\n"
                "- 区分研究判断、情绪反应和市场噪音。\n"
                "- 定期检查行业和个股集中度，避免单一风险暴露过高。",
                "## 风险提示\n"
                f"{MANDATORY_DISCLAIMER}\n"
                "本复盘仅基于用户录入的交易记录和系统计算规则，"
                "用于行为复盘和投资教育，不评价用户应选择哪只股票。",
            ]
        )

    def _format_rate(self, value: float | None) -> str:
        if value is None:
            return "暂无可计算数据"
        return f"{value * 100:.2f}%"

    def _format_days(self, value: float | None) -> str:
        if value is None:
            return "暂无可计算数据"
        return f"{value:.2f} 天"

    def _top_concentration(self, items: list[ConcentrationItem]) -> str:
        if not items:
            return "暂无可计算数据"
        top_item = items[0]
        return f"{top_item.name}（{top_item.ratio * 100:.2f}%）"
