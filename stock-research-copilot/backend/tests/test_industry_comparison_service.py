from app.providers.peer_stocks.mock import MockPeerStockProvider
from app.services.compliance_service import COMPLIANCE_DISCLAIMER
from app.services.industry_compare_service import IndustryCompareService
from app.services.stock_resolver import StockResolver


def test_industry_compare_service_returns_target_and_peer_metrics() -> None:
    service = IndustryCompareService(
        stock_resolver=StockResolver(),
        peer_stock_provider=MockPeerStockProvider(),
    )

    response = service.compare("比亚迪")

    assert response.stock.symbol == "002594.SZ"
    assert response.industry == "汽车整车"
    assert len(response.comparison) >= 3
    assert response.comparison[0].is_target is True
    assert response.comparison[0].metrics.market_cap == 690000000000
    assert response.comparison[0].metrics.revenue == 424061000000
    assert response.comparison[0].metrics.return_1m == 3.8
    assert any(item.metrics.net_profit is None for item in response.comparison)
    assert response.ai_summary.format == "markdown"
    assert "## 行业对比摘要" in response.ai_summary.content
    assert "规模、盈利能力、成长性、估值" in response.ai_summary.content
    assert response.ai_summary.content.endswith(COMPLIANCE_DISCLAIMER)
    assert "谁更值得买" not in response.ai_summary.content
    assert "买入" not in response.ai_summary.content
    assert "卖出" not in response.ai_summary.content
    assert "持有" not in response.ai_summary.content


def test_industry_compare_service_handles_missing_peer_data_conservatively() -> None:
    service = IndustryCompareService(
        stock_resolver=StockResolver(),
        peer_stock_provider=MockPeerStockProvider(),
    )

    response = service.compare("0700.HK")

    assert response.stock.symbol == "0700.HK"
    assert response.industry == "互联网服务"
    assert any(item.metrics.return_1y is None for item in response.comparison)
    assert "N/A" in response.ai_summary.content
    assert response.compliance_result.risk_level == "low"
