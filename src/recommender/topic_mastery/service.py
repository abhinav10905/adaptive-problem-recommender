
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from recommender.database.models import (
    CodingProblem,
    PlatformAccount,
    ProblemAttempt,
    ProblemSubmission,
    ProblemTopic,
    Topic,
    TopicMastery,
    User,
)


DIFFICULTY_WEIGHTS = {
    "easy": 1,
    "medium": 2,
    "hard": 3,
}

MASTERY_WEIGHTS = {
    "difficulty": 0.40,
    "first_attempt": 0.20,
    "coverage": 0.20,
    "consistency": 0.10,
    "recency": 0.10,
}

RECENCY_WINDOW_DAYS = 30
CONSISTENCY_TARGET_DAYS = 10


def _as_utc(value: datetime) -> datetime:
    """Normalize a datetime to timezone-aware UTC."""

    if value is None:
        return None

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def _get_mastery_level(score: float) -> str:
    """Convert a mastery score into a descriptive level."""

    if score < 25:
        return "Beginner"

    if score < 50:
        return "Developing"

    if score < 75:
        return "Proficient"

    return "Advanced"


def _get_problem_topic_ids(
    db: Session,
    problem_id: UUID,
) -> list:
    """Return all distinct topics associated with a problem."""

    return list(
        db.scalars(
            select(ProblemTopic.topic_id)
            .where(
                ProblemTopic.problem_id == problem_id
            )
            .distinct()
        ).all()
    )


def _recalculate_problem_topic_masteries(
    db: Session,
    user_id: UUID,
    problem_id: UUID,
) -> None:
    """
    Recalculate mastery for every topic associated with a problem.

    This is essential for multi-topic problems. One attempt can
    contribute to Arrays, Recursion, Trees, or other linked topics.
    """

    topic_ids = _get_problem_topic_ids(
        db,
        problem_id,
    )

    for topic_id in topic_ids:
        update_topic_mastery(
            db,
            user_id,
            topic_id,
        )


def _calculate_topic_metrics(
    db: Session,
    user_id: UUID,
    topic_id: UUID,
) -> dict:
    """
    Calculate topic mastery using distinct problems.

    The latest attempt determines solved status.

    First-submission success is calculated from actual
    ProblemSubmission records.
    """

    topic_problem_ids = set(
        db.scalars(
            select(ProblemTopic.problem_id)
            .where(
                ProblemTopic.topic_id == topic_id
            )
            .distinct()
        ).all()
    )

    attempt_rows = db.execute(
        select(
            ProblemAttempt.id,
            ProblemAttempt.problem_id,
            ProblemAttempt.is_solved,
            ProblemAttempt.attempted_at,
            CodingProblem.difficulty,
        )
        .join(
            CodingProblem,
            CodingProblem.id == ProblemAttempt.problem_id,
        )
        .join(
            ProblemTopic,
            ProblemTopic.problem_id == ProblemAttempt.problem_id,
        )
        .where(
            ProblemAttempt.user_id == user_id,
            ProblemTopic.topic_id == topic_id,
        )
        .order_by(
            ProblemAttempt.attempted_at.asc(),
            ProblemAttempt.id.asc(),
        )
    ).all()

    attempts_by_problem = {}

    last_practiced_at = None
    practice_days = set()

    now = datetime.now(timezone.utc)

    consistency_cutoff = now - timedelta(
        days=RECENCY_WINDOW_DAYS
    )

    for row in attempt_rows:
        (
            attempt_id,
            problem_id,
            is_solved,
            attempted_at,
            difficulty,
        ) = row

        attempted_at = _as_utc(attempted_at)

        if problem_id not in attempts_by_problem:
            attempts_by_problem[problem_id] = {
                "difficulty": difficulty,
                "attempts": [],
            }

        attempts_by_problem[problem_id]["attempts"].append({
            "id": attempt_id,
            "is_solved": is_solved,
            "attempted_at": attempted_at,
        })

        if (
            last_practiced_at is None
            or attempted_at > last_practiced_at
        ):
            last_practiced_at = attempted_at

        if attempted_at >= consistency_cutoff:
            practice_days.add(attempted_at.date())

    # Retrieve actual submission history.
    submission_rows = db.execute(
        select(
            ProblemAttempt.problem_id,
            ProblemSubmission.submission_number,
            ProblemSubmission.is_accepted,
            ProblemSubmission.submitted_at,
            ProblemSubmission.id,
        )
        .join(
            ProblemAttempt,
            ProblemAttempt.id == ProblemSubmission.problem_attempt_id,
        )
        .join(
            ProblemTopic,
            ProblemTopic.problem_id == ProblemAttempt.problem_id,
        )
        .where(
            ProblemAttempt.user_id == user_id,
            ProblemTopic.topic_id == topic_id,
        )
        .order_by(
            ProblemAttempt.attempted_at.asc(),
            ProblemSubmission.submission_number.asc(),
            ProblemSubmission.submitted_at.asc(),
            ProblemSubmission.id.asc(),
        )
    ).all()

    first_submission_by_problem = {}

    for row in submission_rows:
        problem_id = row.problem_id

        if problem_id not in first_submission_by_problem:
            first_submission_by_problem[problem_id] = (
                row.is_accepted
            )

    total_attempted = len(attempts_by_problem)
    total_solved = 0

    total_difficulty_weight = 0
    solved_difficulty_weight = 0

    for problem_id, problem_data in attempts_by_problem.items():
        difficulty = str(
            problem_data["difficulty"] or "easy"
        ).strip().lower()

        difficulty_weight = DIFFICULTY_WEIGHTS.get(
            difficulty,
            1,
        )

        total_difficulty_weight += difficulty_weight

        # Attempts are ordered oldest first.
        latest_attempt = problem_data["attempts"][-1]

        was_solved = bool(
            latest_attempt["is_solved"]
        )

        if was_solved:
            total_solved += 1
            solved_difficulty_weight += difficulty_weight

    total_problems = len(topic_problem_ids)

    accuracy = (
        (total_solved / total_attempted) * 100
        if total_attempted
        else 0.0
    )

    difficulty_score = (
        (
            solved_difficulty_weight
            / total_difficulty_weight
        ) * 100
        if total_difficulty_weight
        else 0.0
    )

    submission_history_problems = len(
        first_submission_by_problem
    )

    first_submission_successes = sum(
        1
        for accepted in first_submission_by_problem.values()
        if accepted
    )

    first_attempt_success_percentage = (
        (
            first_submission_successes
            / submission_history_problems
        ) * 100
        if submission_history_problems
        else None
    )

    coverage_percentage = (
        min(
            (total_attempted / total_problems) * 100,
            100.0,
        )
        if total_problems
        else 0.0
    )

    consistency_score = min(
        (
            len(practice_days)
            / CONSISTENCY_TARGET_DAYS
        ) * 100,
        100.0,
    )

    recency_score = 0.0

    if last_practiced_at is not None:
        elapsed_seconds = max(
            0.0,
            (now - last_practiced_at).total_seconds(),
        )

        recency_score = max(
            0.0,
            100.0 * (
                1.0
                - elapsed_seconds
                / (
                    RECENCY_WINDOW_DAYS
                    * 24
                    * 60
                    * 60
                )
            ),
        )

    if submission_history_problems:
        mastery_score = (
            difficulty_score * MASTERY_WEIGHTS["difficulty"]
            + first_attempt_success_percentage
            * MASTERY_WEIGHTS["first_attempt"]
            + coverage_percentage * MASTERY_WEIGHTS["coverage"]
            + consistency_score * MASTERY_WEIGHTS["consistency"]
            + recency_score * MASTERY_WEIGHTS["recency"]
        )

    else:
        available_weight = (
            1.0 - MASTERY_WEIGHTS["first_attempt"]
        )

        mastery_score = (
            difficulty_score * MASTERY_WEIGHTS["difficulty"]
            + coverage_percentage * MASTERY_WEIGHTS["coverage"]
            + consistency_score * MASTERY_WEIGHTS["consistency"]
            + recency_score * MASTERY_WEIGHTS["recency"]
        ) / available_weight

    # Require a minimum number of distinct attempted problems
    # before mastery can enter a higher level.
    if total_attempted < 3:
        mastery_score = min(
            mastery_score,
            24.99,
        )

    elif total_attempted < 5:
        mastery_score = min(
            mastery_score,
            49.99,
        )

    elif total_attempted < 10:
        mastery_score = min(
            mastery_score,
            74.99,
        )

    mastery_score = round(
        max(
            0.0,
            min(mastery_score, 100.0),
        ),
        2,
    )

    return {
        "mastery_score": mastery_score,
        "mastery_level": _get_mastery_level(
            mastery_score
        ),
        "problems_attempted": total_attempted,
        "problems_solved": total_solved,
        "accuracy_percentage": round(
            accuracy,
            2,
        ),
        "difficulty_score": round(
            difficulty_score,
            2,
        ),
        "first_attempt_success_percentage": (
            round(
                first_attempt_success_percentage,
                2,
            )
            if first_attempt_success_percentage is not None
            else None
        ),
        "submission_history_problems": (
            submission_history_problems
        ),
        "coverage_percentage": round(
            coverage_percentage,
            2,
        ),
        "consistency_score": round(
            consistency_score,
            2,
        ),
        "recency_score": round(
            recency_score,
            2,
        ),
        "last_practiced_at": last_practiced_at,
    }


def create_topic(db: Session, payload):
    """Create a new topic."""

    name = payload.name.strip()

    if not name:
        raise ValueError(
            "Topic name cannot be empty."
        )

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

        raise ValueError(
            "A topic with this name already exists."
        )

    return topic


def get_topics(db: Session):
    """Return all topics."""

    return db.scalars(
        select(Topic).order_by(Topic.name)
    ).all()


def create_problem(db: Session, payload):
    """Create a coding problem and associate it with topics."""

    topic_ids = set(payload.topic_ids)

    if not topic_ids:
        raise ValueError(
            "At least one topic must be selected."
        )

    topics = db.scalars(
        select(Topic).where(
            Topic.id.in_(topic_ids)
        )
    ).all()

    if len(topics) != len(topic_ids):
        raise ValueError(
            "One or more selected topics do not exist."
        )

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
        select(CodingProblem).order_by(
            CodingProblem.title
        )
    ).all()


def record_attempt(
    db: Session,
    user: User,
    payload,
):
    """Record a user's attempt and update affected topic mastery."""

    problem = db.get(
        CodingProblem,
        payload.problem_id,
    )

    if problem is None:
        raise ValueError(
            "Coding problem not found."
        )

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

        _recalculate_problem_topic_masteries(
            db,
            user.id,
            problem.id,
        )

        db.commit()
        db.refresh(attempt)

    except Exception:
        db.rollback()
        raise

    return attempt


def update_attempt(
    db: Session,
    user: User,
    attempt_id: UUID,
    payload,
):
    """Update an existing attempt and recalculate topic mastery."""

    attempt = db.scalar(
        select(ProblemAttempt).where(
            ProblemAttempt.id == attempt_id,
            ProblemAttempt.user_id == user.id,
        )
    )

    if attempt is None:
        raise ValueError(
            "Problem attempt not found or does not belong to you."
        )

    update_data = payload.model_dump(
        exclude_unset=True
    )

    if not update_data:
        raise ValueError(
            "At least one field must be provided."
        )

    if (
        "is_solved" in update_data
        and update_data["is_solved"] is None
    ):
        raise ValueError(
            "is_solved cannot be null."
        )

    if (
        "attempts_count" in update_data
        and update_data["attempts_count"] is None
    ):
        raise ValueError(
            "attempts_count cannot be null."
        )

    try:
        for field, value in update_data.items():
            setattr(
                attempt,
                field,
                value,
            )

        db.flush()

        _recalculate_problem_topic_masteries(
            db,
            user.id,
            attempt.problem_id,
        )

        db.commit()
        db.refresh(attempt)

    except Exception:
        db.rollback()
        raise

    return attempt


def record_submission(
    db: Session,
    user: User,
    attempt_id: UUID,
    payload,
):
    """Record an individual submission for the user's own attempt."""

    attempt = db.scalar(
        select(ProblemAttempt).where(
            ProblemAttempt.id == attempt_id,
            ProblemAttempt.user_id == user.id,
        )
    )

    if attempt is None:
        raise ValueError(
            "Problem attempt not found or does not belong to you."
        )

    latest_submission_number = db.scalar(
        select(
            func.max(
                ProblemSubmission.submission_number
            )
        ).where(
            ProblemSubmission.problem_attempt_id == attempt.id
        )
    )

    expected_number = (
        (latest_submission_number or 0) + 1
    )

    if payload.submission_number != expected_number:
        raise ValueError(
            f"Next submission number must be {expected_number}."
        )

    submission_data = {
        "user_id": user.id,
        "problem_attempt_id": attempt.id,
        "submission_number": payload.submission_number,
        "is_accepted": payload.is_accepted,
    }

    if payload.submitted_at is not None:
        submission_data["submitted_at"] = _as_utc(
            payload.submitted_at
        )

    submission = ProblemSubmission(
        **submission_data
    )

    db.add(submission)

    try:
        db.flush()

        _recalculate_problem_topic_masteries(
            db,
            user.id,
            attempt.problem_id,
        )

        db.commit()
        db.refresh(submission)

    except IntegrityError:
        db.rollback()

        raise ValueError(
            "This submission number already exists for this attempt."
        )

    except Exception:
        db.rollback()
        raise

    return submission


def update_topic_mastery(
    db: Session,
    user_id: UUID,
    topic_id: UUID,
):
    """Recalculate and save one user's mastery for a topic."""

    metrics = _calculate_topic_metrics(
        db,
        user_id,
        topic_id,
    )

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

    mastery.mastery_score = metrics["mastery_score"]
    mastery.problems_attempted = metrics["problems_attempted"]
    mastery.problems_solved = metrics["problems_solved"]
    mastery.accuracy_percentage = metrics["accuracy_percentage"]
    mastery.last_practiced_at = metrics["last_practiced_at"]
    mastery.updated_at = datetime.now(timezone.utc)

    db.flush()

    return mastery


def get_user_topic_mastery(
    db: Session,
    user: User,
):
    """Return mastery records with dynamically calculated metrics."""

    masteries = db.scalars(
        select(TopicMastery)
        .where(
            TopicMastery.user_id == user.id
        )
        .order_by(
            TopicMastery.mastery_score.asc()
        )
    ).all()

    results = []

    for mastery in masteries:
        metrics = _calculate_topic_metrics(
            db,
            user.id,
            mastery.topic_id,
        )

        results.append({
            "id": mastery.id,
            "topic_id": mastery.topic_id,
            "mastery_score": metrics["mastery_score"],
            "mastery_level": metrics["mastery_level"],
            "problems_attempted": metrics["problems_attempted"],
            "problems_solved": metrics["problems_solved"],
            "accuracy_percentage": metrics["accuracy_percentage"],
            "difficulty_score": metrics["difficulty_score"],
            "first_attempt_success_percentage": (
                metrics["first_attempt_success_percentage"]
            ),
            "submission_history_problems": (
                metrics["submission_history_problems"]
            ),
            "coverage_percentage": metrics["coverage_percentage"],
            "consistency_score": metrics["consistency_score"],
            "recency_score": metrics["recency_score"],
            "last_practiced_at": metrics["last_practiced_at"],
            "updated_at": mastery.updated_at,
        })

    return results
