from app.models import UserProfile
from app.repositories.user_profiles import UserProfileRepository
from app.schemas.user_profile import (
    DEFAULT_FOCUS_FACTORS,
    DEFAULT_INVESTMENT_STYLE,
    DEFAULT_MARKET_PREFERENCE,
    DEFAULT_RISK_PROFILE,
    UserProfileResponse,
    UserProfileUpdateRequest,
)
from app.services.watchlist_service import MOCK_USER_ID


class UserProfileService:
    """Manage mock-user research preferences used by report generation."""

    def __init__(
        self,
        *,
        repository: UserProfileRepository,
    ) -> None:
        self.repository = repository

    def get_profile(self, *, user_id: str = MOCK_USER_ID) -> UserProfileResponse:
        profile = self.repository.get_by_user_id(user_id)
        if profile is None:
            return self.default_profile(user_id=user_id)
        return self._to_response(profile)

    def upsert_profile(
        self,
        *,
        request: UserProfileUpdateRequest,
        user_id: str = MOCK_USER_ID,
    ) -> UserProfileResponse:
        profile = self.repository.get_by_user_id(user_id)
        payload = request.model_dump(mode="json")

        if profile is None:
            profile = self.repository.create(
                user_id=user_id,
                market_preference=payload["market_preference"],
                industries=payload["industries"],
                investment_style=payload["investment_style"],
                risk_profile=payload["risk_profile"],
                focus_factors=payload["focus_factors"],
            )
        else:
            profile = self.repository.update(
                profile,
                market_preference=payload["market_preference"],
                industries=payload["industries"],
                investment_style=payload["investment_style"],
                risk_profile=payload["risk_profile"],
                focus_factors=payload["focus_factors"],
            )

        self.repository.session.commit()
        self.repository.session.refresh(profile)
        return self._to_response(profile)

    def default_profile(self, *, user_id: str = MOCK_USER_ID) -> UserProfileResponse:
        return UserProfileResponse(
            user_id=user_id,
            market_preference=DEFAULT_MARKET_PREFERENCE,
            industries=[],
            investment_style=DEFAULT_INVESTMENT_STYLE,
            risk_profile=DEFAULT_RISK_PROFILE,
            focus_factors=DEFAULT_FOCUS_FACTORS.copy(),
        )

    def _to_response(self, profile: UserProfile) -> UserProfileResponse:
        return UserProfileResponse(
            user_id=profile.user_id,
            market_preference=profile.market_preference,
            industries=profile.industries,
            investment_style=profile.investment_style,
            risk_profile=profile.risk_profile,
            focus_factors=profile.focus_factors,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )
