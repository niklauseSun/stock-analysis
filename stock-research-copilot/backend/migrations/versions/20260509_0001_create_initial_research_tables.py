"""create initial research tables

Revision ID: 20260509_0001
Revises:
Create Date: 2026-05-09 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20260509_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "stocks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("market", sa.String(length=32), nullable=False),
        sa.Column("exchange", sa.String(length=64), nullable=False),
        sa.Column("industry", sa.String(length=128), nullable=True),
        sa.Column("currency", sa.String(length=16), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "symbol",
            "market",
            "exchange",
            name="uq_stocks_symbol_market_exchange",
        ),
    )
    op.create_index(op.f("ix_stocks_exchange"), "stocks", ["exchange"], unique=False)
    op.create_index(op.f("ix_stocks_market"), "stocks", ["market"], unique=False)
    op.create_index(op.f("ix_stocks_symbol"), "stocks", ["symbol"], unique=False)

    op.create_table(
        "stock_reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=True),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("report_type", sa.String(length=64), nullable=False),
        sa.Column("input_query", sa.Text(), nullable=False),
        sa.Column("market_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("news", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("announcements", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("ai_report", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("compliance_result", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("model_name", sa.String(length=128), nullable=False),
        sa.Column("prompt_version", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_stock_reports_created_at"),
        "stock_reports",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_stock_reports_report_type"),
        "stock_reports",
        ["report_type"],
        unique=False,
    )
    op.create_index(op.f("ix_stock_reports_symbol"), "stock_reports", ["symbol"], unique=False)
    op.create_index(op.f("ix_stock_reports_user_id"), "stock_reports", ["user_id"], unique=False)

    op.create_table(
        "query_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column("symbol", sa.String(length=32), nullable=False),
        sa.Column("user_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_query_logs_created_at"), "query_logs", ["created_at"], unique=False)
    op.create_index(op.f("ix_query_logs_status"), "query_logs", ["status"], unique=False)
    op.create_index(op.f("ix_query_logs_symbol"), "query_logs", ["symbol"], unique=False)
    op.create_index(op.f("ix_query_logs_user_id"), "query_logs", ["user_id"], unique=False)

    op.create_table(
        "llm_call_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("request_id", sa.String(length=128), nullable=False),
        sa.Column("report_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("model_name", sa.String(length=128), nullable=False),
        sa.Column("prompt_version", sa.String(length=64), nullable=False),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False),
        sa.Column("completion_tokens", sa.Integer(), nullable=False),
        sa.Column("total_tokens", sa.Integer(), nullable=False),
        sa.Column("cost", sa.Numeric(precision=12, scale=6), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["report_id"], ["stock_reports.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("request_id"),
    )
    op.create_index(
        op.f("ix_llm_call_logs_created_at"),
        "llm_call_logs",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_llm_call_logs_report_id"),
        "llm_call_logs",
        ["report_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_llm_call_logs_request_id"),
        "llm_call_logs",
        ["request_id"],
        unique=False,
    )
    op.create_index(op.f("ix_llm_call_logs_status"), "llm_call_logs", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_llm_call_logs_status"), table_name="llm_call_logs")
    op.drop_index(op.f("ix_llm_call_logs_request_id"), table_name="llm_call_logs")
    op.drop_index(op.f("ix_llm_call_logs_report_id"), table_name="llm_call_logs")
    op.drop_index(op.f("ix_llm_call_logs_created_at"), table_name="llm_call_logs")
    op.drop_table("llm_call_logs")

    op.drop_index(op.f("ix_query_logs_user_id"), table_name="query_logs")
    op.drop_index(op.f("ix_query_logs_symbol"), table_name="query_logs")
    op.drop_index(op.f("ix_query_logs_status"), table_name="query_logs")
    op.drop_index(op.f("ix_query_logs_created_at"), table_name="query_logs")
    op.drop_table("query_logs")

    op.drop_index(op.f("ix_stock_reports_user_id"), table_name="stock_reports")
    op.drop_index(op.f("ix_stock_reports_symbol"), table_name="stock_reports")
    op.drop_index(op.f("ix_stock_reports_report_type"), table_name="stock_reports")
    op.drop_index(op.f("ix_stock_reports_created_at"), table_name="stock_reports")
    op.drop_table("stock_reports")

    op.drop_index(op.f("ix_stocks_symbol"), table_name="stocks")
    op.drop_index(op.f("ix_stocks_market"), table_name="stocks")
    op.drop_index(op.f("ix_stocks_exchange"), table_name="stocks")
    op.drop_table("stocks")
