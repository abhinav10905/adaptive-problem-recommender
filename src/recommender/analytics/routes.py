from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from recommender.analytics.schemas import AnalyticsResponse
from recommender.analytics.service import get_user_analytics
from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user


router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get(
    "/my-analytics",
    response_model=AnalyticsResponse,
)
def get_my_analytics(
    db: DbSession,
    current_user: CurrentUser,
    days: int = Query(default=30, ge=7, le=90),
    recent_limit: int = Query(default=10, ge=1, le=50),
):
    return get_user_analytics(
        db=db,
        current_user=current_user,
        days=days,
        recent_limit=recent_limit,
    )