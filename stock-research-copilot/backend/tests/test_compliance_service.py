from app.services.compliance_service import COMPLIANCE_DISCLAIMER, ComplianceService


def test_compliance_service_rewrites_high_risk_investment_advice() -> None:
    service = ComplianceService()

    result = service.check_and_rewrite("建议买入，该股明天必涨")

    assert "建议买入" not in result.text
    assert "必涨" not in result.text
    assert result.text.endswith(COMPLIANCE_DISCLAIMER)
    assert result.compliance_result.passed is False
    assert result.compliance_result.risk_level == "high"
    assert result.compliance_result.matched_terms == ["建议买入", "必涨"]
    assert "rewrite_high_risk_content" in result.compliance_result.actions
    assert "append_disclaimer" in result.compliance_result.actions


def test_compliance_service_passes_low_risk_text_and_appends_disclaimer() -> None:
    service = ComplianceService()

    result = service.check_and_rewrite("## 核心摘要\n基于公开资料整理公司近期动态。")

    assert result.compliance_result.passed is True
    assert result.compliance_result.risk_level == "low"
    assert result.compliance_result.matched_terms == []
    assert result.text.endswith(COMPLIANCE_DISCLAIMER)
    assert "append_disclaimer" in result.compliance_result.actions


def test_compliance_service_rewrites_medium_risk_text_and_adds_risk_note() -> None:
    service = ComplianceService()

    result = service.check_and_rewrite("公司存在上涨空间，推荐关注后续订单变化。")

    assert "上涨空间" not in result.text
    assert "推荐关注" not in result.text
    assert "方向性判断" in result.text
    assert result.text.endswith(COMPLIANCE_DISCLAIMER)
    assert result.compliance_result.passed is True
    assert result.compliance_result.risk_level == "medium"
    assert result.compliance_result.matched_terms == ["推荐关注", "上涨空间"]
    assert "replace_sensitive_terms" in result.compliance_result.actions
    assert "append_risk_warning" in result.compliance_result.actions


def test_compliance_service_normalizes_duplicate_disclaimer_to_bottom() -> None:
    service = ComplianceService()

    result = service.check_and_rewrite(
        f"{COMPLIANCE_DISCLAIMER}\n\n## 风险提示\n市场存在不确定性。"
    )

    assert result.text.count(COMPLIANCE_DISCLAIMER) == 1
    assert result.text.endswith(COMPLIANCE_DISCLAIMER)
    assert "normalize_disclaimer" in result.compliance_result.actions


def test_compliance_service_rewrites_extended_high_risk_terms() -> None:
    service = ComplianceService()

    result = service.check_and_rewrite("现在上车，可以冲，确定上涨，不会亏。")

    assert "现在上车" not in result.text
    assert "可以冲" not in result.text
    assert "确定上涨" not in result.text
    assert "不会亏" not in result.text
    assert result.compliance_result.risk_level == "high"
