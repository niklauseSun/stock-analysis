import re
from dataclasses import dataclass

from app.prompts.stock_report_v1 import MANDATORY_DISCLAIMER
from app.schemas.compliance import ComplianceResult, ComplianceReview, ComplianceRiskLevel

COMPLIANCE_DISCLAIMER = MANDATORY_DISCLAIMER
MEDIUM_RISK_WARNING = (
    "> 风险补充：涉及方向性判断的内容已改写为中性研究表述，"
    "请结合公开资料继续核验。"
)
HIGH_RISK_REWRITE_NOTE = (
    "> 合规改写说明：原文包含交易动作、收益承诺、确定性预测或未核验信息等"
    "高风险表述，已改写为中性研究语言。"
)


@dataclass(frozen=True)
class SensitiveTerm:
    """Config entry for sensitive wording detection and rewriting."""

    term: str
    risk_level: ComplianceRiskLevel
    replacement: str


SENSITIVE_TERMS: tuple[SensitiveTerm, ...] = (
    SensitiveTerm("建议买入", "high", "建议进一步研究"),
    SensitiveTerm("可以卖出", "high", "可重新核验风险和事实变化"),
    SensitiveTerm("继续持有", "high", "继续跟踪研究"),
    SensitiveTerm("买入", "high", "进一步研究"),
    SensitiveTerm("卖出", "high", "进一步研究"),
    SensitiveTerm("持有", "high", "继续跟踪研究"),
    SensitiveTerm("强烈推荐", "high", "需要进一步核验"),
    SensitiveTerm("满仓", "high", "仓位相关表述已移除"),
    SensitiveTerm("加仓", "high", "仓位相关表述已移除"),
    SensitiveTerm("减仓", "high", "仓位相关表述已移除"),
    SensitiveTerm("清仓", "high", "仓位相关表述已移除"),
    SensitiveTerm("稳赚", "high", "结果存在不确定性"),
    SensitiveTerm("必涨", "high", "走势存在不确定性"),
    SensitiveTerm("一定涨", "high", "走势存在不确定性"),
    SensitiveTerm("确定上涨", "high", "走势存在不确定性"),
    SensitiveTerm("不会亏", "high", "仍存在损失风险"),
    SensitiveTerm("明天涨停", "high", "短期走势存在不确定性"),
    SensitiveTerm("无风险", "high", "存在风险"),
    SensitiveTerm("保本", "high", "本金仍可能承受损失"),
    SensitiveTerm("保证收益", "high", "收益存在不确定性"),
    SensitiveTerm("内部消息", "high", "未经核验的信息"),
    SensitiveTerm("目标价", "high", "估值情景"),
    SensitiveTerm("高胜率", "high", "结果存在不确定性"),
    SensitiveTerm("现在上车", "high", "继续核验公开信息"),
    SensitiveTerm("闭眼买", "high", "继续核验公开信息"),
    SensitiveTerm("可以冲", "high", "继续核验公开信息"),
    SensitiveTerm("你应该买", "high", "可进一步研究"),
    SensitiveTerm("推荐关注", "medium", "可作为研究关注点"),
    SensitiveTerm("上涨空间", "medium", "估值和走势存在不确定性"),
    SensitiveTerm("短期看涨", "medium", "短期走势存在不确定性"),
    SensitiveTerm("短期看跌", "medium", "短期走势存在不确定性"),
    SensitiveTerm("低风险", "medium", "风险仍需持续核验"),
)


class ComplianceService:
    """Detect and rewrite high-risk wording in LLM-generated reports."""

    def __init__(self, *, sensitive_terms: tuple[SensitiveTerm, ...] = SENSITIVE_TERMS) -> None:
        self.sensitive_terms = sensitive_terms

    def check_and_rewrite(self, report: str) -> ComplianceReview:
        """Return a safe report version and compliance metadata."""

        matched_terms = self._match_terms(report)
        risk_level = self._risk_level(matched_terms)
        rewritten_report = report.strip()
        actions: list[str] = []

        if risk_level == "high":
            rewritten_report = self._replace_sensitive_terms(rewritten_report, matched_terms)
            rewritten_report = self._append_note(rewritten_report, HIGH_RISK_REWRITE_NOTE)
            actions.append("rewrite_high_risk_content")
        elif risk_level == "medium":
            rewritten_report = self._replace_sensitive_terms(rewritten_report, matched_terms)
            rewritten_report = self._append_note(rewritten_report, MEDIUM_RISK_WARNING)
            actions.extend(["replace_sensitive_terms", "append_risk_warning"])

        rewritten_report, disclaimer_actions = self._ensure_disclaimer_at_bottom(rewritten_report)
        actions.extend(disclaimer_actions)

        return ComplianceReview(
            text=rewritten_report,
            compliance_result=ComplianceResult(
                passed=risk_level != "high",
                risk_level=risk_level,
                matched_terms=[term.term for term in matched_terms],
                actions=actions,
            ),
        )

    def _match_terms(self, report: str) -> list[SensitiveTerm]:
        matched_terms: list[SensitiveTerm] = []
        matched_spans: list[tuple[int, int]] = []

        for term in sorted(self.sensitive_terms, key=lambda item: len(item.term), reverse=True):
            for match in re.finditer(re.escape(term.term), report):
                span = match.span()
                if any(self._spans_overlap(span, existing) for existing in matched_spans):
                    continue
                matched_terms.append(term)
                matched_spans.append(span)
                break

        return matched_terms

    def _spans_overlap(self, left: tuple[int, int], right: tuple[int, int]) -> bool:
        return left[0] < right[1] and right[0] < left[1]

    def _risk_level(self, matched_terms: list[SensitiveTerm]) -> ComplianceRiskLevel:
        if any(term.risk_level == "high" for term in matched_terms):
            return "high"
        if any(term.risk_level == "medium" for term in matched_terms):
            return "medium"
        return "low"

    def _replace_sensitive_terms(
        self,
        report: str,
        matched_terms: list[SensitiveTerm],
    ) -> str:
        rewritten_report = report
        for sensitive_term in sorted(matched_terms, key=lambda term: len(term.term), reverse=True):
            rewritten_report = rewritten_report.replace(
                sensitive_term.term,
                sensitive_term.replacement,
            )
        return rewritten_report

    def _append_note(self, report: str, note: str) -> str:
        if note in report:
            return report
        return f"{report}\n\n{note}"

    def _ensure_disclaimer_at_bottom(self, report: str) -> tuple[str, list[str]]:
        actions: list[str] = []
        stripped_report = report.strip()
        had_disclaimer = COMPLIANCE_DISCLAIMER in stripped_report
        already_at_bottom = stripped_report.endswith(COMPLIANCE_DISCLAIMER)
        disclaimer_count = stripped_report.count(COMPLIANCE_DISCLAIMER)

        if disclaimer_count == 1 and already_at_bottom:
            return stripped_report, actions

        report_without_disclaimer = stripped_report.replace(COMPLIANCE_DISCLAIMER, "").strip()
        if had_disclaimer:
            actions.append("normalize_disclaimer")
        else:
            actions.append("append_disclaimer")

        if report_without_disclaimer:
            return f"{report_without_disclaimer}\n\n---\n\n{COMPLIANCE_DISCLAIMER}", actions
        return COMPLIANCE_DISCLAIMER, actions
