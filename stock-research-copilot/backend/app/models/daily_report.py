import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import Date, DateTime, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.models.base import Base
from app.models.types import json_document_type


class DailyReport(Base):
    """Persisted daily AI report generated from a user's watchlist snapshot."""

    __tablename__ = "daily_reports"
    __table_args__ = (
        Index("ix_daily_reports_user_report_date", "user_id", "report_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    report_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    content: Mapped[dict[str, Any]] = mapped_column(
        json_document_type(),
        default=dict,
        nullable=False,
    )
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
