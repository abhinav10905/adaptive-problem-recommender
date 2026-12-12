
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user

from recommender.topic_mastery.schemas import (
    TopicCreate,
    TopicResponse,
    CodingProblemCreate,
    CodingProblemResponse,
    ProblemAttemptCreate,
    ProblemAttemptResponse,
    TopicMasteryResponse,
    ProblemSubmissionCreate,
    ProblemSubmissionResponse,
)

from recommender.topic_mastery.service import (
    create_topic,
    get_topics,
    create_problem,
    get_problems,
    record_attempt,
    get_user_topic_mastery,
    record_submission,
)


router = APIRouter(
    prefix="/topic-mastery",
    tags=["Topic Mastery"],
)


DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


# Only administrators can create shared topics and problems.
def require_admin(current_user: CurrentUser) -> User:
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required.",
        )

    return current_user


AdminUser = Annotated[User, Depends(require_admin)]


@router.post(
    "/topics",
    response_model=TopicResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_topic(
    payload: TopicCreate,
    db: DbSession,
    current_user: AdminUser,
):
    try:
        return create_topic(db, payload)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )


@router.get(
    "/topics",
    response_model=list[TopicResponse],
)
def list_topics(
    db: DbSession,
    current_user: CurrentUser,
):
    return get_topics(db)


@router.post(
    "/problems",
    response_model=CodingProblemResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_problem(
    payload: CodingProblemCreate,
    db: DbSession,
    current_user: AdminUser,
):
    try:
        return create_problem(db, payload)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


@router.get(
    "/problems",
    response_model=list[CodingProblemResponse],
)
def list_problems(
    db: DbSession,
    current_user: CurrentUser,
):
    return get_problems(db)


@router.post(
    "/attempts",
    response_model=ProblemAttemptResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_problem_attempt(
    payload: ProblemAttemptCreate,
    db: DbSession,
    current_user: CurrentUser,
):
    try:
        return record_attempt(db, current_user, payload)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


@router.post(
    "/attempts/{attempt_id}/submissions",
    response_model=ProblemSubmissionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_problem_submission(
    attempt_id: UUID,
    payload: ProblemSubmissionCreate,
    db: DbSession,
    current_user: CurrentUser,
):
    try:
        return record_submission(
            db,
            current_user,
            attempt_id,
            payload,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


@router.get(
    "/my-mastery",
    response_model=list[TopicMasteryResponse],
)
def get_my_topic_mastery(
    db: DbSession,
    current_user: CurrentUser,
):
    return get_user_topic_mastery(db, current_user)
