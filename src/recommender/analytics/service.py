from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID

from sqlalchemy import case, distinct, func, select
from sqlalchemy.orm import Session

from recommender.database.models import (
    CodingProblem,
    ProblemAttempt,
    ProblemTopic,
    Topic,
    TopicMastery,
    User,
)

from recommender.analytics.schemas import (
    AnalyticsOverview,
    AnalyticsResponse,
    DailyActivity,
    DifficultyAnalytics,
    RecentActivity,
    TimeAnalytics,
    TopicAnalytics,
)


def get_user_analytics(
    db: Session,
    current_user: User,
    days: int = 30,
    recent_limit: int = 10,
) -> AnalyticsResponse:
    """
    Generate analytics using only the authenticated user's
    in-app problem attempts and topic mastery records.
    """

    today = datetime.now(timezone.utc).date()
    start_date = today - timedelta(days=days - 1)

    start_datetime = datetime.combine(
        start_date,
        time.min,
        tzinfo=timezone.utc,
    )

    # -------------------------------------------------
    # 1. Performance overview
    # -------------------------------------------------

    overview_query = select(
        func.count(ProblemAttempt.id),
        func.count(distinct(ProblemAttempt.problem_id)),
        func.coalesce(
            func.sum(
                case(
                    (ProblemAttempt.is_solved.is_(True), 1),
                    else_=0,
                )
            ),
            0,
        ),
    ).where(
        ProblemAttempt.user_id == current_user.id,
        ProblemAttempt.attempted_at >= start_datetime,
    )

    total_attempts, unique_problems, solved_attempts = (
        db.execute(overview_query).one()
    )

    total_attempts = int(total_attempts or 0)
    unique_problems = int(unique_problems or 0)
    solved_attempts = int(solved_attempts or 0)

    unsolved_attempts = max(
        total_attempts - solved_attempts,
        0,
    )

    accuracy = (
        round((solved_attempts / total_attempts) * 100, 2)
        if total_attempts > 0
        else 0.0
    )

    overview = AnalyticsOverview(
        total_attempts=total_attempts,
        unique_problems_attempted=unique_problems,
        solved_attempts=solved_attempts,
        unsolved_attempts=unsolved_attempts,
        accuracy_percentage=accuracy,
    )

    # -------------------------------------------------
    # 2. Daily activity
    # -------------------------------------------------

    daily_query = (
        select(
            func.date(ProblemAttempt.attempted_at).label(
                "activity_date"
            ),
            func.count(ProblemAttempt.id).label("attempts"),
            func.coalesce(
                func.sum(
                    case(
                        (ProblemAttempt.is_solved.is_(True), 1),
                        else_=0,
                    )
                ),
                0,
            ).label("solved"),
        )
        .where(
            ProblemAttempt.user_id == current_user.id,
            ProblemAttempt.attempted_at >= start_datetime,
        )
        .group_by(
            func.date(ProblemAttempt.attempted_at)
        )
        .order_by(
            func.date(ProblemAttempt.attempted_at)
        )
    )

    daily_rows = db.execute(daily_query).all()

    daily_lookup = {}

    for row in daily_rows:
        activity_date = row.activity_date

        if isinstance(activity_date, datetime):
            activity_date = activity_date.date()

        daily_lookup[activity_date] = {
            "attempts": int(row.attempts or 0),
            "solved": int(row.solved or 0),
        }

    daily_activity = []

    for day_offset in range(days):
        activity_date = start_date + timedelta(
            days=day_offset
        )

        values = daily_lookup.get(
            activity_date,
            {
                "attempts": 0,
                "solved": 0,
            },
        )

        daily_activity.append(
            DailyActivity(
                activity_date=activity_date,
                attempts=values["attempts"],
                solved=values["solved"],
            )
        )

    # -------------------------------------------------
    # 3. Difficulty breakdown
    # -------------------------------------------------

    difficulty_query = (
        select(
            CodingProblem.difficulty,
            func.count(ProblemAttempt.id).label("attempts"),
            func.coalesce(
                func.sum(
                    case(
                        (ProblemAttempt.is_solved.is_(True), 1),
                        else_=0,
                    )
                ),
                0,
            ).label("solved"),
        )
        .join(
            CodingProblem,
            CodingProblem.id == ProblemAttempt.problem_id,
        )
        .where(
            ProblemAttempt.user_id == current_user.id,
            ProblemAttempt.attempted_at >= start_datetime,
        )
        .group_by(CodingProblem.difficulty)
    )

    difficulty_rows = db.execute(difficulty_query).all()

    difficulty_lookup = {}

    for row in difficulty_rows:
        difficulty = str(row.difficulty or "Unknown").title()

        difficulty_lookup[difficulty] = {
            "attempts": int(row.attempts or 0),
            "solved": int(row.solved or 0),
        }

    difficulty_breakdown = []

    for difficulty in ("Easy", "Medium", "Hard"):
        values = difficulty_lookup.get(
            difficulty,
            {
                "attempts": 0,
                "solved": 0,
            },
        )

        attempts = values["attempts"]
        solved = values["solved"]

        difficulty_accuracy = (
            round((solved / attempts) * 100, 2)
            if attempts > 0
            else 0.0
        )

        difficulty_breakdown.append(
            DifficultyAnalytics(
                difficulty=difficulty,
                attempts=attempts,
                solved=solved,
                accuracy_percentage=difficulty_accuracy,
            )
        )

    # Include any additional difficulty labels found in the database.
    for difficulty, values in difficulty_lookup.items():
        if difficulty in ("Easy", "Medium", "Hard"):
            continue

        attempts = values["attempts"]
        solved = values["solved"]

        difficulty_breakdown.append(
            DifficultyAnalytics(
                difficulty=difficulty,
                attempts=attempts,
                solved=solved,
                accuracy_percentage=(
                    round((solved / attempts) * 100, 2)
                    if attempts > 0
                    else 0.0
                ),
            )
        )

    # -------------------------------------------------
    # 4. Topic performance
    # -------------------------------------------------

    topic_query = (
        select(
            TopicMastery,
            Topic.name,
        )
        .join(
            Topic,
            Topic.id == TopicMastery.topic_id,
        )
        .where(
            TopicMastery.user_id == current_user.id,
        )
        .order_by(
            TopicMastery.mastery_score.desc()
        )
    )

    topic_rows = db.execute(topic_query).all()

    topic_performance = []

    for mastery, topic_name in topic_rows:
        topic_performance.append(
            TopicAnalytics(
                topic_id=mastery.topic_id,
                topic_name=topic_name,
                mastery_score=round(
                    float(mastery.mastery_score or 0),
                    2,
                ),
                problems_attempted=int(
                    mastery.problems_attempted or 0
                ),
                problems_solved=int(
                    mastery.problems_solved or 0
                ),
                accuracy_percentage=round(
                    float(mastery.accuracy_percentage or 0),
                    2,
                ),
                last_practiced_at=mastery.last_practiced_at,
            )
        )

    # -------------------------------------------------
    # 5. Time analysis
    # -------------------------------------------------

    time_query = select(
        func.coalesce(
            func.sum(ProblemAttempt.time_taken_minutes),
            0,
        ),
        func.count(ProblemAttempt.time_taken_minutes),
    ).where(
        ProblemAttempt.user_id == current_user.id,
        ProblemAttempt.attempted_at >= start_datetime,
        ProblemAttempt.time_taken_minutes.is_not(None),
    )

    total_time, timed_attempts = db.execute(
        time_query
    ).one()

    total_time = float(total_time or 0)
    timed_attempts = int(timed_attempts or 0)

    average_time = (
        round(total_time / timed_attempts, 2)
        if timed_attempts > 0
        else 0.0
    )

    time_analysis = TimeAnalytics(
        total_time_minutes=round(total_time, 2),
        total_time_hours=round(total_time / 60, 2),
        timed_attempts=timed_attempts,
        average_time_per_attempt=average_time,
    )

    # -------------------------------------------------
    # 6. Recent activity
    # -------------------------------------------------

    recent_query = (
        select(
            ProblemAttempt,
            CodingProblem,
        )
        .join(
            CodingProblem,
            CodingProblem.id == ProblemAttempt.problem_id,
        )
        .where(
            ProblemAttempt.user_id == current_user.id,
        )
        .order_by(
            ProblemAttempt.attempted_at.desc()
        )
        .limit(recent_limit)
    )

    recent_rows = db.execute(recent_query).all()

    recent_activity = []

    for attempt, problem in recent_rows:
        recent_activity.append(
            RecentActivity(
                attempt_id=attempt.id,
                problem_id=problem.id,
                problem_title=problem.title,
                platform=problem.platform,
                difficulty=str(
                    problem.difficulty or "Unknown"
                ).title(),
                is_solved=attempt.is_solved,
                attempts_count=attempt.attempts_count,
                time_taken_minutes=attempt.time_taken_minutes,
                attempted_at=attempt.attempted_at,
            )
        )

    # -------------------------------------------------
    # Final response
    # -------------------------------------------------

    return AnalyticsResponse(
        period_days=days,
        overview=overview,
        daily_activity=daily_activity,
        difficulty_breakdown=difficulty_breakdown,
        topic_performance=topic_performance,
        time_analysis=time_analysis,
        recent_activity=recent_activity,
    )