from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MarketPreference = Literal["CN", "HK", "US", "ALL"]
InvestmentStyle = Literal["value", "growth", "dividend", "short_term", "long_term"]
RiskProfile = Literal["conservative", "balanced", "aggressive"]
FocusFactor = Literal["financials", "news", "valuation", "technical", "policy", "risk"]

DEFAULT_MARKET_PREFERENCE: MarketPreference = "ALL"
DEFAULT_INVESTMENT_STYLE: InvestmentStyle = "long_term"
DEFAULT_RISK_PROFILE: RiskProfile = "balanced"
DEFAULT_FOCUS_FACTORS: list[FocusFactor] = ["financials", "risk"]


class UserProfileUpdateRequest(BaseModel):
    """Request payload for updating mock-user research preferences."""

    model_config = ConfigDict(extra="forbid")

    market_preference: MarketPreference = DEFAULT_MARKET_PREFERENCE
    industries: list[str] = Field(default_factory=list, max_length=20)
    investment_style: InvestmentStyle = DEFAULT_INVESTMENT_STYLE
    risk_profile: RiskProfile = DEFAULT_RISK_PROFILE
    focus_factors: list[FocusFactor] = Field(default_factory=lambda: DEFAULT_FOCUS_FACTORS.copy())

    @field_validator("industries")
    @classmethod
    def normalize_industries(cls, value: list[str]) -> list[str]:
        normalized: list[str] = []
        seen: set[str] = set()
        for industry in value:
            clean_industry = industry.strip()
            if not clean_industry or clean_industry in seen:
                continue
            if len(clean_industry) > 64:
                raise ValueError("Industry names must be 64 characters or fewer")
            normalized.append(clean_industry)
            seen.add(clean_industry)
        return normalized

    @field_validator("focus_factors")
    @classmethod
    def normalize_focus_factors(cls, value: list[FocusFactor]) -> list[FocusFactor]:
        normalized: list[FocusFactor] = []
        seen: set[FocusFactor] = set()
        for factor in value:
            if factor in seen:
                continue
            normalized.append(factor)
            seen.add(factor)
        if not normalized:
            raise ValueError("At least one focus factor is required")
        return normalized


class UserProfileResponse(BaseModel):
    """Persisted research preferences used to personalize report prompts."""

    model_config = ConfigDict(extra="forbid")

    user_id: str
    market_preference: MarketPreference
    industries: list[str]
    investment_style: InvestmentStyle
    risk_profile: RiskProfile
    focus_factors: list[FocusFactor]
    created_at: datetime | None = None
    updated_at: datetime | None = None
