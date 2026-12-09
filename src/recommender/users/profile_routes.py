
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user
from recommender.users.schemas import (
    UserResponse,
    UserProfileUpdate,
    UserPreferenceUpdate,
    UserPreferenceResponse,
)
from recommender.users.service import (
    update_user_profile,
    get_user_preferences,
    update_user_preferences,
)


router = APIRouter(
    prefix="/users",
    tags=["User Profiles"],
)


DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_profile(current_user: CurrentUser):
    """Get the current user's profile."""

    return current_user


@router.patch(
    "/me",
    response_model=UserResponse,
)
def update_profile(
    profile_data: UserProfileUpdate,
    db: DbSession,
    current_user: CurrentUser,
):
    """Update the current user's profile."""

    try:
        return update_user_profile(
            db,
            current_user,
            profile_data
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update user profile.",
        )


@router.get(
    "/me/preferences",
    response_model=UserPreferenceResponse,
)
def get_preferences(
    db: DbSession,
    current_user: CurrentUser,
):
    """Get the current user's learning preferences."""

    return get_user_preferences(db, current_user)


@router.put(
    "/me/preferences",
    response_model=UserPreferenceResponse,
)
def update_preferences(
    preference_data: UserPreferenceUpdate,
    db: DbSession,
    current_user: CurrentUser,
):
    """Update the current user's learning preferences."""

    try:
        return update_user_preferences(
            db,
            current_user,
            preference_data
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update user preferences.",
        )
