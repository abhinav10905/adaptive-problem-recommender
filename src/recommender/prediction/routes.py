
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user

from recommender.prediction.schemas import (
    ProgressPredictionResponse,
)
from recommender.prediction.service import (
    predict_user_progress,
)


router = APIRouter(
    prefix="/prediction",
    tags=["Progress Prediction"],
)

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get(
    "/progress",
    response_model=ProgressPredictionResponse,
)
def get_progress_prediction(
    db: DbSession,
    current_user: CurrentUser,
    forecast_days: Annotated[int, Query(ge=1, le=365)] = 30,
    history_days: Annotated[int, Query(ge=1, le=365)] = 30,
):
    try:
        return predict_user_progress(
            db=db,
            user_id=current_user.id,
            forecast_days=forecast_days,
            history_days=history_days,
        )
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate progress prediction.",
        )
