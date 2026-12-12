
from datetime import datetime, timedelta, timezone
from collections import defaultdict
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


FORECAST_DAYS = 30
HISTORY_DAYS = 30


def predict_user_progress(
    db: Session,
    user_id: UUID,
) -> ProgressPredictionResponse:

    now = datetime.now(timezone.utc)
    recent_start = now - timedelta(days=HISTORY_DAYS)
    previous_start = recent_start - timedelta(days=HISTORY_DAYS)

    attempts = db.scalars(
        select(ProblemAttempt)
        .where(ProblemAttempt.user_id == user_id)
        .order_by(ProblemAttempt.attempted_at.asc())
    ).all()

    total_attempted = len(attempts)

    all_solved_ids = {
        attempt.problem_id
        for attempt in attempts
        if attempt.is_solved
    }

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

    recent_solved_ids = {
        attempt.problem_id
        for attempt in recent_attempts
        if attempt.is_solved
    }

    previous_solved_ids = {
        attempt.problem_id
        for attempt in previous_attempts
        if attempt.is_solved
    }

    total_solved = len(all_solved_ids)
    recent_solved = len(recent_solved_ids)
    previous_solved = len(previous_solved_ids)

    recent_daily_rate = recent_solved / HISTORY_DAYS

    projected_additional = round(
        recent_daily_rate * FORECAST_DAYS
    )

    projected_total = total_solved + projected_additional

    recent_practice_minutes = sum(
        attempt.time_taken_minutes or 0
        for attempt in recent_attempts
    )

    average_daily_minutes = (
        recent_practice_minutes / HISTORY_DAYS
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

    if len(attempts) < 3:
        trend = "insufficient_data"
    elif recent_solved > previous_solved:
        trend = "improving"
    elif recent_solved < previous_solved:
        trend = "declining"
    else:
        trend = "stable"

    if len(attempts) < 5:
        confidence = "low"
    elif len(attempts) < 20:
        confidence = "moderate"
    else:
        confidence = "high"

    mastery_records = db.execute(
        select(TopicMastery, Topic.name)
        .join(Topic, Topic.id == TopicMastery.topic_id)
        .where(TopicMastery.user_id == user_id)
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
        forecast_days=FORECAST_DAYS,
        history_days=HISTORY_DAYS,
        total_problems_attempted=total_attempted,
        total_problems_solved=total_solved,
        recent_problems_attempted=len(recent_attempts),
        recent_problems_solved=recent_solved,
        previous_period_solved=previous_solved,
        recent_daily_solve_rate=round(recent_daily_rate, 2),
        projected_additional_solved=projected_additional,
        projected_total_solved=projected_total,
        recent_practice_minutes=recent_practice_minutes,
        average_daily_practice_minutes=round(
            average_daily_minutes, 2
        ),
        daily_goal_minutes=daily_goal,
        daily_goal_completion_percentage=round(
            goal_completion, 2
        ),
        progress_trend=trend,
        data_confidence=confidence,
        topics=topic_snapshots,
    )
