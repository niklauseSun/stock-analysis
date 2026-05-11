import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.models.base import Base
from app.models.types import json_document_type


class UserProfile(Base):
    """Mock-user research preferences for report personalization."""

    __tablename__ = "user_profiles"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_user_profiles_user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    market_preference: Mapped[str] = mapped_column(String(16), nullable=False, default="ALL")
    industries: Mapped[list[str]] = mapped_column(
        json_document_type(),
        default=list,
        nullable=False,
    )
    investment_style: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="long_term",
    )
    risk_profile: Mapped[str] = mapped_column(String(32), nullable=False, default="balanced")
    focus_factors: Mapped[list[str]] = mapped_column(
        json_document_type(),
        default=list,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
