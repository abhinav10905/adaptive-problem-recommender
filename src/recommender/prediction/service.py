
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import (
    ProblemAttempt,
    Topic,
    TopicMastery,
    UserPreference,
)

from recommender.prediction.schemas import (
    ProgressPredictionResponse,
    TopicProgressSnapshot,
)


def _get_latest_attempts_by_problem(attempts):
    """Return the latest attempt record for each problem."""
    latest_attempts = {}

    for attempt in attempts:
        existing = latest_attempts.get(attempt.problem_id)

        if (
            existing is None
            or attempt.attempted_at > existing.attempted_at
            or (
                attempt.attempted_at == existing.attempted_at
                and str(attempt.id) > str(existing.id)
            )
        ):
            latest_attempts[attempt.problem_id] = attempt

    return latest_attempts


def predict_user_progress(
    db: Session,
    user_id: UUID,
    forecast_days: int = 30,
    history_days: int = 30,
) -> ProgressPredictionResponse:

    now = datetime.now(timezone.utc)

    recent_start = now - timedelta(days=history_days)
    previous_start = recent_start - timedelta(days=history_days)

    attempts = db.scalars(
        select(ProblemAttempt)
        .where(ProblemAttempt.user_id == user_id)
        .order_by(
            ProblemAttempt.attempted_at.asc(),
            ProblemAttempt.id.asc(),
        )
    ).all()

    # Overall problem statistics use the latest attempt per problem.
    latest_attempts = _get_latest_attempts_by_problem(attempts)

    total_attempted = len(latest_attempts)

    total_solved = sum(
        1
        for attempt in latest_attempts.values()
        if attempt.is_solved
    )

    # Separate recent and previous periods using history_days.
    recent_attempts = [
        attempt
        for attempt in attempts
        if attempt.attempted_at >= recent_start
    ]

    previous_attempts = [
        attempt
        for attempt in attempts
        if previous_start <= attempt.attempted_at < recent_start
    ]

    recent_latest = _get_latest_attempts_by_problem(
        recent_attempts
    )

    previous_latest = _get_latest_attempts_by_problem(
        previous_attempts
    )

    recent_attempted = len(recent_latest)

    recent_solved = sum(
        1
        for attempt in recent_latest.values()
        if attempt.is_solved
    )

    previous_solved = sum(
        1
        for attempt in previous_latest.values()
        if attempt.is_solved
    )

    # Average daily solving rate over the selected history period.
    recent_daily_rate = recent_solved / history_days

    # Project additional solved problems over the selected forecast period.
    projected_additional = round(
        recent_daily_rate * forecast_days
    )

    projected_total = total_solved + projected_additional

    # Practice-time statistics.
    recent_practice_minutes = sum(
        attempt.time_taken_minutes or 0
        for attempt in recent_attempts
    )

    average_daily_minutes = (
        recent_practice_minutes / history_days
    )

    preference = db.scalar(
        select(UserPreference).where(
            UserPreference.user_id == user_id
        )
    )

    daily_goal = (
        preference.daily_goal_minutes
        if preference
        else 60
    )

    goal_completion = (
        average_daily_minutes / daily_goal * 100
        if daily_goal > 0
        else 0.0
    )

    # Compare solved problems in two equal-length periods.
    if total_attempted < 3:
        trend = "insufficient_data"
    elif recent_solved > previous_solved:
        trend = "improving"
    elif recent_solved < previous_solved:
        trend = "declining"
    else:
        trend = "stable"

    # Confidence uses recent distinct problem activity.
    if recent_attempted < 5:
        confidence = "low"
    elif recent_attempted < 20:
        confidence = "moderate"
    else:
        confidence = "high"

    # Retrieve the user's current topic mastery.
    mastery_records = db.execute(
        select(TopicMastery, Topic.name)
        .join(
            Topic,
            Topic.id == TopicMastery.topic_id,
        )
        .where(
            TopicMastery.user_id == user_id
        )
        .order_by(Topic.name)
    ).all()

    topic_snapshots = [
        TopicProgressSnapshot(
            topic_id=mastery.topic_id,
            topic_name=topic_name,
            mastery_score=mastery.mastery_score,
            accuracy_percentage=mastery.accuracy_percentage,
            problems_attempted=mastery.problems_attempted,
            problems_solved=mastery.problems_solved,
        )
        for mastery, topic_name in mastery_records
    ]

    return ProgressPredictionResponse(
        generated_at=now,
        forecast_days=forecast_days,
        history_days=history_days,
        total_problems_attempted=total_attempted,
        total_problems_solved=total_solved,
        recent_problems_attempted=recent_attempted,
        recent_problems_solved=recent_solved,
        previous_period_solved=previous_solved,
        recent_daily_solve_rate=round(
            recent_daily_rate,
            2,
        ),
        projected_additional_solved=projected_additional,
        projected_total_solved=projected_total,
        recent_practice_minutes=recent_practice_minutes,
        average_daily_practice_minutes=round(
            average_daily_minutes,
            2,
        ),
        daily_goal_minutes=daily_goal,
        daily_goal_completion_percentage=round(
            goal_completion,
            2,
        ),
        progress_trend=trend,
        data_confidence=confidence,
        topics=topic_snapshots,
    )
