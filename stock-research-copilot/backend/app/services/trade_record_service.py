import csv
from io import StringIO
from typing import Any

from fastapi import status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import TradeRecord
from app.repositories.trades import TradeRecordRepository
from app.schemas.trade import (
    TradeImportResponse,
    TradeRecordCreateRequest,
    TradeRecordResponse,
)
from app.services.stock_resolver import StockResolver
from app.services.watchlist_service import MOCK_USER_ID

REQUIRED_CSV_FIELDS = (
    "symbol",
    "name",
    "side",
    "price",
    "quantity",
    "fee",
    "traded_at",
    "note",
)
MAX_CSV_ROWS = 1_000


class TradeRecordService:
    """Create, import, and list mock-user trade records."""

    def __init__(
        self,
        *,
        session: Session,
        stock_resolver: StockResolver,
        repository: TradeRecordRepository | None = None,
    ) -> None:
        self.session = session
        self.stock_resolver = stock_resolver
        self.repository = repository or TradeRecordRepository(session)

    def create_record(
        self,
        *,
        request: TradeRecordCreateRequest,
        user_id: str = MOCK_USER_ID,
    ) -> TradeRecordResponse:
        symbol, name = self._normalize_symbol_name(symbol=request.symbol, name=request.name)
        record = self.repository.create(
            user_id=user_id,
            symbol=symbol,
            name=name,
            side=request.side,
            price=request.price,
            quantity=request.quantity,
            fee=request.fee,
            traded_at=request.traded_at,
            note=request.note,
        )
        self.session.commit()
        self.session.refresh(record)
        return self._to_response(record)

    def list_records(self, *, user_id: str = MOCK_USER_ID) -> list[TradeRecordResponse]:
        return [self._to_response(record) for record in self.repository.list_by_user(user_id)]

    def import_csv(
        self,
        *,
        csv_content: str,
        user_id: str = MOCK_USER_ID,
    ) -> TradeImportResponse:
        rows, errors = self._parse_csv_rows(csv_content)
        if errors:
            raise self._csv_validation_error(errors)

        created_records: list[TradeRecord] = []
        for row in rows:
            request = TradeRecordCreateRequest.model_validate(row)
            symbol, name = self._normalize_symbol_name(symbol=request.symbol, name=request.name)
            created_records.append(
                self.repository.create(
                    user_id=user_id,
                    symbol=symbol,
                    name=name,
                    side=request.side,
                    price=request.price,
                    quantity=request.quantity,
                    fee=request.fee,
                    traded_at=request.traded_at,
                    note=request.note,
                )
            )

        self.session.commit()
        for record in created_records:
            self.session.refresh(record)

        return TradeImportResponse(
            imported_count=len(created_records),
            records=[self._to_response(record) for record in created_records],
        )

    def _parse_csv_rows(
        self,
        csv_content: str,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        if len(csv_content.encode("utf-8")) > 1_000_000:
            return [], [{"row": 0, "field": "csv_content", "message": "CSV content is too large"}]

        reader = csv.DictReader(StringIO(csv_content.strip()))
        errors: list[dict[str, Any]] = []
        if not reader.fieldnames:
            return [], [{"row": 1, "field": "header", "message": "CSV header is required"}]

        missing_fields = [field for field in REQUIRED_CSV_FIELDS if field not in reader.fieldnames]
        if missing_fields:
            return [], [
                {
                    "row": 1,
                    "field": "header",
                    "message": f"Missing required fields: {', '.join(missing_fields)}",
                }
            ]

        rows: list[dict[str, Any]] = []
        for row_number, raw_row in enumerate(reader, start=2):
            if row_number > MAX_CSV_ROWS + 1:
                errors.append(
                    {
                        "row": row_number,
                        "field": "csv_content",
                        "message": f"CSV row limit exceeded: {MAX_CSV_ROWS}",
                    }
                )
                break

            row = {field: (raw_row.get(field) or "").strip() for field in REQUIRED_CSV_FIELDS}
            try:
                TradeRecordCreateRequest.model_validate(row)
            except ValidationError as exc:
                errors.extend(self._format_row_errors(row_number=row_number, exc=exc))
                continue
            rows.append(row)

        if not rows and not errors:
            errors.append({"row": 1, "field": "csv_content", "message": "CSV has no data rows"})

        return rows, errors

    def _format_row_errors(
        self,
        *,
        row_number: int,
        exc: ValidationError,
    ) -> list[dict[str, Any]]:
        errors: list[dict[str, Any]] = []
        for error in exc.errors():
            field = ".".join(str(part) for part in error["loc"])
            errors.append(
                {
                    "row": row_number,
                    "field": field,
                    "message": error["msg"],
                }
            )
        return errors

    def _csv_validation_error(self, errors: list[dict[str, Any]]) -> AppError:
        self.session.rollback()
        return AppError(
            code="TRADE_CSV_VALIDATION_ERROR",
            message="CSV import contains invalid rows",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details={"errors": errors},
        )

    def _normalize_symbol_name(self, *, symbol: str, name: str) -> tuple[str, str]:
        try:
            stock = self.stock_resolver.resolve(symbol)
            return stock.symbol, stock.name
        except AppError:
            try:
                stock = self.stock_resolver.resolve(name)
                return stock.symbol, stock.name
            except AppError:
                return symbol.strip().upper(), name.strip()

    def _to_response(self, record: TradeRecord) -> TradeRecordResponse:
        return TradeRecordResponse(
            id=record.id,
            user_id=record.user_id,
            symbol=record.symbol,
            name=record.name,
            side=record.side,
            price=float(record.price),
            quantity=float(record.quantity),
            fee=float(record.fee),
            traded_at=record.traded_at,
            note=record.note,
            created_at=record.created_at,
        )
