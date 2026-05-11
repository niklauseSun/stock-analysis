"""create daily reports table

Revision ID: 20260509_0003
Revises: 20260509_0002
Create Date: 2026-05-09 00:00:02.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260509_0003"
down_revision: str | None = "20260509_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "daily_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("report_date", sa.Date(), nullable=False),
        sa.Column("content", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("model_name", sa.String(length=128), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_daily_reports_created_at"),
        "daily_reports",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_daily_reports_report_date"),
        "daily_reports",
        ["report_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_daily_reports_user_id"),
        "daily_reports",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_daily_reports_user_report_date",
        "daily_reports",
        ["user_id", "report_date"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_daily_reports_user_report_date", table_name="daily_reports")
    op.drop_index(op.f("ix_daily_reports_user_id"), table_name="daily_reports")
    op.drop_index(op.f("ix_daily_reports_report_date"), table_name="daily_reports")
    op.drop_index(op.f("ix_daily_reports_created_at"), table_name="daily_reports")
    op.drop_table("daily_reports")
