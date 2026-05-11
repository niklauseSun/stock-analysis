from sqlalchemy import select

from app.models import UserProfile
from app.repositories.base import BaseRepository


class UserProfileRepository(BaseRepository[UserProfile]):
    """Repository for mock-user research profile records."""

    model = UserProfile

    def get_by_user_id(self, user_id: str) -> UserProfile | None:
        statement = select(UserProfile).where(UserProfile.user_id == user_id)
        return self.session.scalar(statement)

    def create(
        self,
        *,
        user_id: str,
        market_preference: str,
        industries: list[str],
        investment_style: str,
        risk_profile: str,
        focus_factors: list[str],
    ) -> UserProfile:
        profile = UserProfile(
            user_id=user_id,
            market_preference=market_preference,
            industries=industries,
            investment_style=investment_style,
            risk_profile=risk_profile,
            focus_factors=focus_factors,
        )
        return self.add(profile)

    def update(
        self,
        profile: UserProfile,
        *,
        market_preference: str,
        industries: list[str],
        investment_style: str,
        risk_profile: str,
        focus_factors: list[str],
    ) -> UserProfile:
        profile.market_preference = market_preference
        profile.industries = industries
        profile.investment_style = investment_style
        profile.risk_profile = risk_profile
        profile.focus_factors = focus_factors
        self.session.flush()
        return profile
