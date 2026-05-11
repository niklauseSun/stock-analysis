import json
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.repositories.trades import TradeRecordRepository
from app.schemas.trade import (
    TradeImportRequest,
    TradeImportResponse,
    TradeRecordCreateRequest,
    TradeRecordResponse,
    TradeReviewResponse,
)
from app.services.stock_resolver import StockResolver
from app.services.trade_record_service import TradeRecordService
from app.services.trade_review_service import TradeReviewService

router = APIRouter(prefix="/trades", tags=["trades"])


@router.post("", response_model=TradeRecordResponse, status_code=status.HTTP_201_CREATED)
def create_trade_record(
    request: TradeRecordCreateRequest,
    session: Annotated[Session, Depends(get_db)],
) -> TradeRecordResponse:
    service = build_trade_record_service(session)
    return service.create_record(request=request)


@router.post("/import", response_model=TradeImportResponse, status_code=status.HTTP_201_CREATED)
async def import_trade_records(
    request: Request,
    session: Annotated[Session, Depends(get_db)],
) -> TradeImportResponse:
    service = build_trade_record_service(session)
    csv_content = await read_csv_content(request)
    return service.import_csv(csv_content=csv_content)


@router.get("", response_model=list[TradeRecordResponse])
def list_trade_records(
    session: Annotated[Session, Depends(get_db)],
) -> list[TradeRecordResponse]:
    service = build_trade_record_service(session)
    return service.list_records()


@router.get("/review", response_model=TradeReviewResponse)
def review_trade_records(
    session: Annotated[Session, Depends(get_db)],
) -> TradeReviewResponse:
    service = TradeReviewService(
        session=session,
        repository=TradeRecordRepository(session),
    )
    return service.review()


async def read_csv_content(request: Request) -> str:
    body = await request.body()
    if len(body) > 1_000_000:
        raise AppError(
            code="TRADE_IMPORT_TOO_LARGE",
            message="CSV import payload is too large",
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        )

    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        try:
            payload = json.loads(body.decode("utf-8"))
            return TradeImportRequest.model_validate(payload).csv_content
        except (UnicodeDecodeError, json.JSONDecodeError, ValidationError) as exc:
            raise AppError(
                code="TRADE_IMPORT_REQUEST_INVALID",
                message="Invalid CSV import request",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            ) from exc

    try:
        return body.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise AppError(
            code="TRADE_IMPORT_REQUEST_INVALID",
            message="CSV content must be UTF-8 encoded",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        ) from exc


def build_trade_record_service(session: Session) -> TradeRecordService:
    return TradeRecordService(
        session=session,
        stock_resolver=StockResolver(),
        repository=TradeRecordRepository(session),
    )
