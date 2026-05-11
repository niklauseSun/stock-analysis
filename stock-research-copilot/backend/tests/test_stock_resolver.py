import pytest

from app.core.errors import AppError
from app.services.stock_resolver import StockResolver


@pytest.fixture
def resolver() -> StockResolver:
    return StockResolver()


@pytest.mark.parametrize(
    ("keyword", "expected_symbol", "expected_name", "expected_market", "expected_exchange"),
    [
        ("比亚迪", "002594.SZ", "比亚迪", "CN", "SZSE"),
        ("002594", "002594.SZ", "比亚迪", "CN", "SZSE"),
        ("002594.SZ", "002594.SZ", "比亚迪", "CN", "SZSE"),
        ("贵州茅台", "600519.SH", "贵州茅台", "CN", "SSE"),
        ("600519", "600519.SH", "贵州茅台", "CN", "SSE"),
        ("英伟达", "NVDA", "英伟达", "US", "NASDAQ"),
        ("NVDA", "NVDA", "英伟达", "US", "NASDAQ"),
        ("腾讯", "0700.HK", "腾讯控股", "HK", "HKEX"),
        ("0700.HK", "0700.HK", "腾讯控股", "HK", "HKEX"),
    ],
)
def test_resolve_stock_examples(
    resolver: StockResolver,
    keyword: str,
    expected_symbol: str,
    expected_name: str,
    expected_market: str,
    expected_exchange: str,
) -> None:
    stock = resolver.resolve(keyword)

    assert stock.symbol == expected_symbol
    assert stock.name == expected_name
    assert stock.market == expected_market
    assert stock.exchange == expected_exchange


def test_resolve_stock_supports_name_fuzzy_match(resolver: StockResolver) -> None:
    stock = resolver.resolve("茅台")

    assert stock.symbol == "600519.SH"
    assert stock.name == "贵州茅台"


def test_resolve_stock_raises_business_error_when_not_found(resolver: StockResolver) -> None:
    with pytest.raises(AppError) as exc_info:
        resolver.resolve("不存在的股票")

    assert exc_info.value.code == "STOCK_NOT_FOUND"
    assert exc_info.value.status_code == 404
