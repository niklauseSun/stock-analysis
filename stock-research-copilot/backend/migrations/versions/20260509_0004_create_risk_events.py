"""create risk events table

Revision ID: 20260509_0004
Revises: 20260509_0003
Create Date: 2026-05-09 00:00:03.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260509_0004"
down_revision: str | None = "20260509_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "risk_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("risk_level", sa.String(length=16), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source", sa.String(length=128), nullable=False),
        sa.Column("source_title", sa.Text(), nullable=False),
        sa.Column("source_url", sa.String(length=2048), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("matched_keywords", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "symbol",
            "event_type",
            "source_type",
            "source_url",
            name="uq_risk_events_symbol_type_source_url",
        ),
    )
    op.create_index(op.f("ix_risk_events_created_at"), "risk_events", ["created_at"], unique=False)
    op.create_index(op.f("ix_risk_events_event_type"), "risk_events", ["event_type"], unique=False)
    op.create_index(
        op.f("ix_risk_events_published_at"),
        "risk_events",
        ["published_at"],
        unique=False,
    )
    op.create_index(op.f("ix_risk_events_risk_level"), "risk_events", ["risk_level"], unique=False)
    op.create_index(op.f("ix_risk_events_source_type"), "risk_events", ["source_type"], unique=False)
    op.create_index(op.f("ix_risk_events_symbol"), "risk_events", ["symbol"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_risk_events_symbol"), table_name="risk_events")
    op.drop_index(op.f("ix_risk_events_source_type"), table_name="risk_events")
    op.drop_index(op.f("ix_risk_events_risk_level"), table_name="risk_events")
    op.drop_index(op.f("ix_risk_events_published_at"), table_name="risk_events")
    op.drop_index(op.f("ix_risk_events_event_type"), table_name="risk_events")
    op.drop_index(op.f("ix_risk_events_created_at"), table_name="risk_events")
    op.drop_table("risk_events")
