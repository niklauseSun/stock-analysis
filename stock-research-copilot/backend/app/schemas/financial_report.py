from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import AIReportSchema
from app.schemas.compliance import ComplianceResult
from app.schemas.stock import StockSchema


class FinancialDataSchema(BaseModel):
    """Structured financial data snapshot used by the first report parser."""

    model_config = ConfigDict(extra="forbid")

    revenue: float | None = Field(default=None, ge=0)
    revenue_yoy: float | None = None
    net_profit: float | None = None
    net_profit_yoy: float | None = None
    gross_margin: float | None = None
    net_margin: float | None = None
    roe: float | None = None
    operating_cashflow: float | None = None
    debt_ratio: float | None = None
    inventory: float | None = Field(default=None, ge=0)
    accounts_receivable: float | None = Field(default=None, ge=0)
    rd_expense: float | None = Field(default=None, ge=0)
    source: str = Field(min_length=1)


class FinancialRatiosSchema(BaseModel):
    """Derived ratios and data quality notes for financial interpretation."""

    model_config = ConfigDict(extra="forbid")

    cashflow_to_net_profit: float | None = None
    inventory_to_revenue: float | None = None
    accounts_receivable_to_revenue: float | None = None
    rd_expense_ratio: float | None = None
    data_quality_notes: list[str] = Field(default_factory=list)


class FinancialReportResponse(BaseModel):
    """API response for a structured financial report."""

    model_config = ConfigDict(extra="forbid")

    report_id: UUID
    stock: StockSchema
    report_type: Literal["financial"] = "financial"
    financial_data: FinancialDataSchema
    ratios: FinancialRatiosSchema
    ai_report: AIReportSchema
    compliance_result: ComplianceResult
    created_at: datetime
