
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from recommender.database.models import (
    CodingProblem,
    PlatformAccount,
    ProblemAttempt,
    ProblemTopic,
    Topic,
    TopicMastery,
    User,
)


def create_topic(db: Session, payload):
    """Create a new topic."""
    name = payload.name.strip()

    if not name:
        raise ValueError("Topic name cannot be empty.")

    topic = Topic(
        name=name,
        description=payload.description,
    )

    db.add(topic)

    try:
        db.commit()
        db.refresh(topic)
    except IntegrityError:
        db.rollback()
        raise ValueError("A topic with this name already exists.")

    return topic


def get_topics(db: Session):
    """Return all topics."""
    return db.scalars(
        select(Topic).order_by(Topic.name)
    ).all()


def create_problem(db: Session, payload):
    """Create a coding problem and associate it with topics."""
    topic_ids = set(payload.topic_ids)

    topics = db.scalars(
        select(Topic).where(Topic.id.in_(topic_ids))
    ).all()

    if len(topics) != len(topic_ids):
        raise ValueError("One or more selected topics do not exist.")

    problem = CodingProblem(
        platform=payload.platform.strip().lower(),
        external_problem_id=payload.external_problem_id.strip(),
        title=payload.title.strip(),
        problem_url=(
            str(payload.problem_url)
            if payload.problem_url
            else None
        ),
        difficulty=payload.difficulty,
    )

    db.add(problem)

    try:
        db.flush()

        for topic in topics:
            db.add(
                ProblemTopic(
                    problem_id=problem.id,
                    topic_id=topic.id,
                )
            )

        db.commit()
        db.refresh(problem)

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "This problem is already registered for that platform."
        )

    return problem


def get_problems(db: Session):
    """Return all registered coding problems."""
    return db.scalars(
        select(CodingProblem).order_by(CodingProblem.title)
    ).all()


def record_attempt(db: Session, user: User, payload):
    """Record a user's attempt and update affected topic mastery."""

    problem = db.get(CodingProblem, payload.problem_id)

    if problem is None:
        raise ValueError("Coding problem not found.")

    if payload.platform_account_id is not None:
        account = db.scalar(
            select(PlatformAccount).where(
                PlatformAccount.id == payload.platform_account_id,
                PlatformAccount.user_id == user.id,
            )
        )

        if account is None:
            raise ValueError(
                "Platform account not found or does not belong to you."
            )

    attempt = ProblemAttempt(
        user_id=user.id,
        problem_id=problem.id,
        platform_account_id=payload.platform_account_id,
        is_solved=payload.is_solved,
        attempts_count=payload.attempts_count,
        time_taken_minutes=payload.time_taken_minutes,
        notes=payload.notes,
    )

    db.add(attempt)

    try:
        db.flush()

        topic_ids = db.scalars(
            select(ProblemTopic.topic_id).where(
                ProblemTopic.problem_id == problem.id
            )
        ).all()

        for topic_id in topic_ids:
            update_topic_mastery(db, user.id, topic_id)

        db.commit()
        db.refresh(attempt)

    except Exception:
        db.rollback()
        raise

    return attempt


def update_topic_mastery(
    db: Session,
    user_id: UUID,
    topic_id: UUID,
):
    """
    Recalculate mastery using distinct problems.

    Mastery formula:
        70% accuracy + 30% problem coverage

    Accuracy:
        Distinct solved problems / distinct attempted problems

    Coverage:
        Distinct attempted problems / total registered
        problems for that topic

    Multiple attempts at the same problem do not inflate
    attempted or solved problem counts.
    """

    topic_problem_ids = set(
        db.scalars(
            select(ProblemTopic.problem_id).where(
                ProblemTopic.topic_id == topic_id
            )
        ).all()
    )

    attempt_rows = db.execute(
        select(
            ProblemAttempt.problem_id,
            ProblemAttempt.is_solved,
            ProblemAttempt.attempted_at,
        )
        .join(
            ProblemTopic,
            ProblemTopic.problem_id == ProblemAttempt.problem_id,
        )
        .where(
            ProblemAttempt.user_id == user_id,
            ProblemTopic.topic_id == topic_id,
        )
    ).all()

    attempted_problem_ids = set()
    solved_problem_ids = set()
    last_practiced_at = None

    for problem_id, is_solved, attempted_at in attempt_rows:
        attempted_problem_ids.add(problem_id)

        if is_solved:
            solved_problem_ids.add(problem_id)

        if (
            last_practiced_at is None
            or attempted_at > last_practiced_at
        ):
            last_practiced_at = attempted_at

    total_attempted = len(attempted_problem_ids)
    total_solved = len(solved_problem_ids)
    total_problems = len(topic_problem_ids)

    accuracy = (
        (total_solved / total_attempted) * 100
        if total_attempted
        else 0.0
    )

    coverage = (
        (total_attempted / total_problems) * 100
        if total_problems
        else 0.0
    )

    mastery_score = (accuracy * 0.70) + (coverage * 0.30)

    mastery = db.scalar(
        select(TopicMastery).where(
            TopicMastery.user_id == user_id,
            TopicMastery.topic_id == topic_id,
        )
    )

    if mastery is None:
        mastery = TopicMastery(
            user_id=user_id,
            topic_id=topic_id,
        )
        db.add(mastery)

    mastery.mastery_score = round(mastery_score, 2)
    mastery.problems_attempted = total_attempted
    mastery.problems_solved = total_solved
    mastery.accuracy_percentage = round(accuracy, 2)
    mastery.last_practiced_at = last_practiced_at
    mastery.updated_at = datetime.now(timezone.utc)

    db.flush()

    return mastery


def get_user_topic_mastery(db: Session, user: User):
    """Return topic mastery records belonging to the user."""
    return db.scalars(
        select(TopicMastery)
        .where(TopicMastery.user_id == user.id)
        .order_by(TopicMastery.mastery_score.asc())
    ).all()
