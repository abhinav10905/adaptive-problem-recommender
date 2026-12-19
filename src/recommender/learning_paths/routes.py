
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user

from recommender.learning_paths.service import (
    get_personalized_learning_path,
)


router = APIRouter(
    prefix="/learning-paths",
    tags=["Personalized Learning Paths"],
)


DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.get("/my-path")
def get_my_learning_path(
    db: DbSession,
    current_user: CurrentUser,
):
    return get_personalized_learning_path(
        db=db,
        user_id=current_user.id,
    )
