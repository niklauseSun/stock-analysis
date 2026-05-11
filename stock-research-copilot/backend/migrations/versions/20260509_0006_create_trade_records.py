"""create trade records table

Revision ID: 20260509_0006
Revises: 20260509_0005
Create Date: 2026-05-09 00:00:05.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260509_0006"
down_revision: str | None = "20260509_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "trade_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("side", sa.String(length=8), nullable=False),
        sa.Column("price", sa.Numeric(18, 4), nullable=False),
        sa.Column("quantity", sa.Numeric(18, 4), nullable=False),
        sa.Column("fee", sa.Numeric(18, 4), nullable=False),
        sa.Column("traded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_trade_records_created_at"), "trade_records", ["created_at"])
    op.create_index(op.f("ix_trade_records_side"), "trade_records", ["side"])
    op.create_index(op.f("ix_trade_records_symbol"), "trade_records", ["symbol"])
    op.create_index(op.f("ix_trade_records_traded_at"), "trade_records", ["traded_at"])
    op.create_index(op.f("ix_trade_records_user_id"), "trade_records", ["user_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_trade_records_user_id"), table_name="trade_records")
    op.drop_index(op.f("ix_trade_records_traded_at"), table_name="trade_records")
    op.drop_index(op.f("ix_trade_records_symbol"), table_name="trade_records")
    op.drop_index(op.f("ix_trade_records_side"), table_name="trade_records")
    op.drop_index(op.f("ix_trade_records_created_at"), table_name="trade_records")
    op.drop_table("trade_records")
