from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.user_profiles import UserProfileRepository
from app.schemas.user_profile import UserProfileResponse, UserProfileUpdateRequest
from app.services.user_profile_service import UserProfileService

router = APIRouter(prefix="/user", tags=["user"])


@router.get("/profile", response_model=UserProfileResponse)
def get_user_profile(
    session: Annotated[Session, Depends(get_db)],
) -> UserProfileResponse:
    service = build_user_profile_service(session)
    return service.get_profile()


@router.put("/profile", response_model=UserProfileResponse)
def update_user_profile(
    request: UserProfileUpdateRequest,
    session: Annotated[Session, Depends(get_db)],
) -> UserProfileResponse:
    service = build_user_profile_service(session)
    return service.upsert_profile(request=request)


def build_user_profile_service(session: Session) -> UserProfileService:
    return UserProfileService(repository=UserProfileRepository(session))
