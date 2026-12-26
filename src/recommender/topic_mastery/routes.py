
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import (
    User,
    CodingProblem,
    ProblemTopic,
)
from recommender.users.routes import get_current_user

from recommender.topic_mastery.schemas import (
    TopicCreate,
    TopicResponse,
    CodingProblemCreate,
    CodingProblemResponse,
    ProblemAttemptCreate,
    ProblemAttemptUpdate,
    ProblemAttemptResponse,
    TopicMasteryResponse,
    ProblemSubmissionCreate,
    ProblemSubmissionResponse,
)

from recommender.topic_mastery.service import (
    create_topic,
    get_topics,
    create_problem,
    record_attempt,
    update_attempt,
    get_user_topic_mastery,
    record_submission,
)

from recommender.topic_mastery.ingestion import (
    initialize_topics,
    sync_leetcode_problems,
    sync_codeforces_problems,
)


router = APIRouter(
    prefix="/topic-mastery",
    tags=["Topic Mastery"],
)


DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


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


@router.post("/topics/initialize")
def initialize_shared_topics(
    db: DbSession,
    current_user: AdminUser,
):
    try:
        return initialize_topics(db)
    except Exception:
        db.rollback()
        raise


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
    "/ingestion/leetcode",
)
def sync_leetcode_ingestion(
    db: DbSession,
    current_user: AdminUser,
    dry_run: bool = Query(default=True),
):
    try:
        return sync_leetcode_problems(
            db,
            dry_run=dry_run,
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/ingestion/codeforces",
)
def sync_codeforces_ingestion(
    db: DbSession,
    current_user: AdminUser,
    dry_run: bool = Query(default=True),
):
    try:
        return sync_codeforces_problems(
            db,
            dry_run=dry_run,
        )
    except Exception:
        db.rollback()
        raise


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
    topic_id: UUID | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
):
    query = select(CodingProblem)

    if topic_id is not None:
        query = (
            query
            .join(
                ProblemTopic,
                ProblemTopic.problem_id == CodingProblem.id,
            )
            .where(ProblemTopic.topic_id == topic_id)
        )

    query = (
        query
        .order_by(CodingProblem.created_at.desc())
        .offset(skip)
        .limit(limit)
    )

    return db.scalars(query).all()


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


@router.patch(
    "/attempts/{attempt_id}",
    response_model=ProblemAttemptResponse,
)
def update_problem_attempt(
    attempt_id: UUID,
    payload: ProblemAttemptUpdate,
    db: DbSession,
    current_user: CurrentUser,
):
    try:
        return update_attempt(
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
