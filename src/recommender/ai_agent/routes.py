from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from recommender.ai_agent.service import analyze_user, train_user_model
from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user

router = APIRouter(prefix="/ai-agent", tags=["AI Learning Agent"])
DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get("/analysis")
def get_ai_analysis(
    db: DbSession,
    current_user: CurrentUser,
):
    """Analyze the authenticated user's four-platform profile and APR history."""
    return analyze_user(db, current_user.id, train=False)


@router.post("/train")
def train_ai_model(
    db: DbSession,
    current_user: CurrentUser,
):
    """Fit and evaluate a user-specific model from real APR attempt outcomes."""
    return train_user_model(db, current_user.id)
