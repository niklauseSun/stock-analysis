from fastapi import status

from app.core.errors import AppError
from app.schemas.stock import StockSchema

MOCK_STOCK_UNIVERSE: tuple[StockSchema, ...] = (
    StockSchema(
        symbol="002594.SZ",
        name="比亚迪",
        market="CN",
        exchange="SZSE",
        currency="CNY",
    ),
    StockSchema(
        symbol="600519.SH",
        name="贵州茅台",
        market="CN",
        exchange="SSE",
        currency="CNY",
    ),
    StockSchema(
        symbol="NVDA",
        name="英伟达",
        market="US",
        exchange="NASDAQ",
        currency="USD",
    ),
    StockSchema(
        symbol="0700.HK",
        name="腾讯控股",
        market="HK",
        exchange="HKEX",
        currency="HKD",
    ),
)

STOCK_ALIASES: dict[str, tuple[str, ...]] = {
    "002594.SZ": ("BYD", "比亚迪股份"),
    "600519.SH": ("茅台", "贵州茅台酒"),
    "NVDA": ("NVIDIA", "NVIDIA CORPORATION", "英伟达公司"),
    "0700.HK": ("腾讯", "TENCENT", "TENCENT HOLDINGS"),
}


class StockResolver:
    """Resolve user-entered stock names or symbols against a mock universe."""

    def __init__(self, stock_universe: tuple[StockSchema, ...] = MOCK_STOCK_UNIVERSE) -> None:
        self.stock_universe = stock_universe

    def resolve(self, keyword: str) -> StockSchema:
        """Return the best matching stock or raise a business error."""

        matches = self.search(keyword)
        if not matches:
            raise AppError(
                code="STOCK_NOT_FOUND",
                message="No stock found for the provided keyword",
                status_code=status.HTTP_404_NOT_FOUND,
                details=None,
            )

        return matches[0]

    def search(self, keyword: str) -> list[StockSchema]:
        """Search by exact symbol first, then by fuzzy name or alias."""

        normalized_keyword = self._normalize_keyword(keyword)
        if not normalized_keyword:
            raise AppError(
                code="STOCK_KEYWORD_REQUIRED",
                message="Stock search keyword is required",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        symbol_match = self._match_symbol(normalized_keyword)
        if symbol_match is not None:
            return [symbol_match]

        return self._match_name_or_alias(normalized_keyword)

    def _match_symbol(self, normalized_keyword: str) -> StockSchema | None:
        symbol_candidates = self._symbol_candidates(normalized_keyword)

        for stock in self.stock_universe:
            if stock.symbol in symbol_candidates:
                return stock

        return None

    def _match_name_or_alias(self, normalized_keyword: str) -> list[StockSchema]:
        keyword_for_text = normalized_keyword.casefold()
        matches: list[StockSchema] = []

        for stock in self.stock_universe:
            searchable_names = (stock.name, *STOCK_ALIASES.get(stock.symbol, ()))
            if any(keyword_for_text in name.casefold() for name in searchable_names):
                matches.append(stock)

        return matches

    def _symbol_candidates(self, normalized_keyword: str) -> set[str]:
        candidates = {normalized_keyword}

        if normalized_keyword.isdigit():
            candidates.add(self._infer_numeric_symbol(normalized_keyword))

            # HK tickers are commonly written with or without leading zeros.
            if len(normalized_keyword) <= 5:
                candidates.add(f"{normalized_keyword.zfill(4)}.HK")

        if normalized_keyword.endswith(".SS"):
            candidates.add(normalized_keyword.removesuffix(".SS") + ".SH")

        return candidates

    def _infer_numeric_symbol(self, symbol: str) -> str:
        """Infer basic A-share or HK suffixes from a plain numeric symbol."""

        if len(symbol) == 6 and symbol.startswith("6"):
            return f"{symbol}.SH"
        if len(symbol) == 6 and symbol.startswith(("0", "2", "3")):
            return f"{symbol}.SZ"
        if len(symbol) <= 5:
            return f"{symbol.zfill(4)}.HK"
        return symbol

    def _normalize_keyword(self, keyword: str) -> str:
        return keyword.strip().upper()
