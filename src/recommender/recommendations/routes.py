
from typing import Annotated
from uuid import UUID
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user

from recommender.recommendations.schemas import (
    DifficultyRecommendationResponse,
    RevisionRecommendationResponse,
)

from recommender.recommendations.service import (
    get_difficulty_recommendations,
    get_revision_recommendations,
)


router = APIRouter(
    prefix="/recommendations",
    tags=["Recommendations"],
)


DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get(
    "/difficulty",
    response_model=list[DifficultyRecommendationResponse],
)
def get_personalized_difficulty(
    db: DbSession,
    current_user: CurrentUser,
    topic_id: UUID | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=50),
):
    """
    Get personalized difficulty recommendations.

    Optionally filter recommendations by topic ID.
    """

    try:
        return get_difficulty_recommendations(
            db=db,
            user_id=current_user.id,
            topic_id=topic_id,
            limit=limit,
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate difficulty recommendations.",
        )


@router.get(
    "/revision",
    response_model=RevisionRecommendationResponse,
)
def get_personalized_revision(
    db: DbSession,
    current_user: CurrentUser,
    plan_date: date | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
):
    """
    Get personalized spaced-revision recommendations.

    Returns due and upcoming problems based on
    the user's previous attempts.
    """

    try:
        return get_revision_recommendations(
            db=db,
            user_id=current_user.id,
            plan_date=plan_date,
            limit=limit,
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate revision recommendations.",
        )
