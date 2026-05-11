from collections.abc import Mapping
from typing import Any

from app.providers.market_data.base import MarketDataProvider, MarketDataProviderError

MOCK_MARKET_DATA: dict[str, dict[str, Any]] = {
    "002594.SZ": {
        "symbol": "002594.SZ",
        "price": 238.5,
        "change": 3.2,
        "change_percent": 1.36,
        "open": 235.1,
        "high": 240.2,
        "low": 233.8,
        "volume": 12000000,
        "turnover": 2860000000,
        "market_cap": 690000000000,
        "pe": 24.5,
        "pb": 4.2,
        "industry": "汽车整车",
        "source": "Mock Market Data",
        "as_of": "2026-05-09T15:00:00+08:00",
    },
    "600519.SH": {
        "symbol": "600519.SH",
        "price": 1688.0,
        "change": -12.5,
        "change_percent": -0.74,
        "open": 1700.0,
        "high": 1710.0,
        "low": 1678.0,
        "volume": 2450000,
        "turnover": 4135000000,
        "market_cap": 2120000000000,
        "pe": 28.1,
        "pb": 8.9,
        "industry": "白酒",
        "source": "Mock Market Data",
        "as_of": "2026-05-09T15:00:00+08:00",
    },
    "NVDA": {
        "symbol": "NVDA",
        "price": 128.4,
        "change": 1.8,
        "change_percent": 1.42,
        "open": 126.9,
        "high": 129.6,
        "low": 125.7,
        "volume": 182000000,
        "turnover": 23368800000,
        "market_cap": 3150000000000,
        "pe": 42.3,
        "pb": 35.8,
        "industry": "Semiconductors",
        "source": "Mock Market Data",
        "as_of": "2026-05-08T16:00:00-04:00",
    },
    "0700.HK": {
        "symbol": "0700.HK",
        "price": 405.2,
        "change": 5.6,
        "change_percent": 1.4,
        "open": 400.0,
        "high": 407.0,
        "low": 398.4,
        "volume": 24600000,
        "turnover": 9967920000,
        "market_cap": 3820000000000,
        "pe": 19.8,
        "pb": 3.7,
        "industry": "互联网服务",
        "source": "Mock Market Data",
        "as_of": "2026-05-09T16:00:00+08:00",
    },
}


class MockMarketDataProvider(MarketDataProvider):
    """Deterministic in-memory market data provider for MVP development."""

    def get_market_data(self, symbol: str) -> Mapping[str, Any]:
        normalized_symbol = symbol.strip().upper()
        if normalized_symbol not in MOCK_MARKET_DATA:
            raise MarketDataProviderError(f"No mock market data for symbol: {symbol}")

        return MOCK_MARKET_DATA[normalized_symbol].copy()
