
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user

from recommender.planner.schemas import DailyPlanResponse
from recommender.planner.service import generate_daily_plan


router = APIRouter(
    prefix="/planner",
    tags=["Daily Problem Planner"],
)


DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get(
    "/daily",
    response_model=DailyPlanResponse,
)
def get_daily_problem_plan(
    db: DbSession,
    current_user: CurrentUser,
    plan_date: date | None = Query(default=None),
):
    """
    Generate a personalized daily coding problem plan.

    Uses the user's daily goal, topic mastery,
    recent performance, and available problems.
    """

    try:
        return generate_daily_plan(
            db=db,
            user_id=current_user.id,
            plan_date=plan_date,
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate the daily problem plan.",
        )
