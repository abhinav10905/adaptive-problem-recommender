
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import (
    CodingProblem,
    ProblemAttempt,
    ProblemTopic,
    Topic,
    TopicMastery,
)


RECENT_ATTEMPT_LIMIT = 10
MIN_ATTEMPTS_FOR_ADJUSTMENT = 3
RECOMMENDATION_LIMIT = 10

EXCLUDED_TOPIC_NAMES = {
    "Admin Permission Test",
}

REVISION_INTERVALS = [1, 3, 7, 14, 30]
DEFAULT_REVISION_LIMIT = 50


def _get_next_difficulty(
    mastery_score: float,
    recent_accuracy: float,
    recent_attempts: int,
) -> tuple[str, str]:
    """
    Select difficulty using topic mastery and recent performance.
    """

    if recent_attempts < MIN_ATTEMPTS_FOR_ADJUSTMENT:
        return (
            "Easy",
            "Not enough recent attempts. Building a foundation first.",
        )

    if mastery_score >= 75 and recent_accuracy >= 80:
        return (
            "Hard",
            "Strong topic mastery and recent solving accuracy.",
        )

    if mastery_score >= 45 and recent_accuracy >= 70:
        return (
            "Medium",
            "Good topic understanding. Medium difficulty is appropriate.",
        )

    if recent_accuracy < 40 or mastery_score < 25:
        return (
            "Easy",
            "More foundational practice is recommended.",
        )

    if mastery_score >= 25:
        return (
            "Medium",
            "Continue practicing at the current learning level.",
        )

    return (
        "Easy",
        "Build consistency with easier problems.",
    )


def _get_recent_performance(
    db: Session,
    user_id: UUID,
    topic_id: UUID,
) -> dict:
    """
    Calculate recent performance from the latest attempts
    on distinct problems.
    """

    rows = db.execute(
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
        .order_by(
            ProblemAttempt.attempted_at.desc(),
            ProblemAttempt.id.desc(),
        )
    ).all()

    latest_by_problem = {}

    for row in rows:
        if row.problem_id not in latest_by_problem:
            latest_by_problem[row.problem_id] = row.is_solved

        if len(latest_by_problem) >= RECENT_ATTEMPT_LIMIT:
            break

    total = len(latest_by_problem)
    solved = sum(latest_by_problem.values())

    accuracy = (
        (solved / total) * 100
        if total
        else 0.0
    )

    return {
        "recent_attempts": total,
        "recent_solved": solved,
        "recent_accuracy_percentage": round(accuracy, 2),
    }


def get_difficulty_recommendations(
    db: Session,
    user_id: UUID,
    topic_id: UUID | None = None,
    limit: int = RECOMMENDATION_LIMIT,
) -> list[dict]:
    """
    Generate personalized problem recommendations.

    Recommendations are calculated separately for each topic.
    Previously attempted problems are excluded.
    Test-only topics are excluded.
    """

    topics_query = select(Topic).where(
        Topic.name.not_in(EXCLUDED_TOPIC_NAMES)
    )

    if topic_id is not None:
        topics_query = topics_query.where(
            Topic.id == topic_id
        )

    topics = db.scalars(
        topics_query.order_by(Topic.name)
    ).all()

    recommendations = []

    for topic in topics:
        mastery = db.scalar(
            select(TopicMastery).where(
                TopicMastery.user_id == user_id,
                TopicMastery.topic_id == topic.id,
            )
        )

        mastery_score = (
            float(mastery.mastery_score)
            if mastery
            else 0.0
        )

        accuracy_percentage = (
            float(mastery.accuracy_percentage)
            if mastery
            else 0.0
        )

        recent = _get_recent_performance(
            db,
            user_id,
            topic.id,
        )

        difficulty, reason = _get_next_difficulty(
            mastery_score,
            recent["recent_accuracy_percentage"],
            recent["recent_attempts"],
        )

        attempted_problem_ids = select(
            ProblemAttempt.problem_id
        ).where(
            ProblemAttempt.user_id == user_id
        )

        problem_query = (
            select(CodingProblem)
            .join(
                ProblemTopic,
                ProblemTopic.problem_id == CodingProblem.id,
            )
            .where(
                ProblemTopic.topic_id == topic.id,
                CodingProblem.difficulty == difficulty,
                CodingProblem.id.not_in(attempted_problem_ids),
            )
            .order_by(
                CodingProblem.title.asc()
            )
            .limit(limit)
        )

        problems = db.scalars(problem_query).all()

        recommendations.append(
            {
                "topic_id": topic.id,
                "topic_name": topic.name,
                "mastery_score": round(mastery_score, 2),
                "accuracy_percentage": round(
                    accuracy_percentage,
                    2,
                ),
                **recent,
                "recommended_difficulty": difficulty,
                "recommendation_reason": reason,
                "problems": problems,
            }
        )

    return recommendations


def _get_revision_interval(
    latest_attempt: ProblemAttempt,
    successful_attempts: int,
) -> tuple[int, str]:
    """
    Calculate the next revision interval.
    """

    if not latest_attempt.is_solved:
        return (
            1,
            "This problem was not solved. Try it again after reviewing the concept.",
        )

    interval_index = min(
        max(successful_attempts - 1, 0),
        len(REVISION_INTERVALS) - 1,
    )

    interval = REVISION_INTERVALS[interval_index]

    return (
        interval,
        f"Review this solved problem after {interval} day(s) to reinforce learning.",
    )


def get_revision_recommendations(
    db: Session,
    user_id: UUID,
    plan_date: date | None = None,
    limit: int = DEFAULT_REVISION_LIMIT,
) -> dict:
    """
    Generate spaced-repetition recommendations
    from the user's previous problem attempts.
    """

    plan_date = plan_date or date.today()

    attempts = db.execute(
        select(
            ProblemAttempt,
            CodingProblem,
        )
        .join(
            CodingProblem,
            CodingProblem.id == ProblemAttempt.problem_id,
        )
        .where(
            ProblemAttempt.user_id == user_id,
        )
        .order_by(
            ProblemAttempt.attempted_at.desc(),
            ProblemAttempt.id.desc(),
        )
    ).all()

    attempts_by_problem = {}

    for attempt, problem in attempts:
        if problem.id not in attempts_by_problem:
            attempts_by_problem[problem.id] = {
                "problem": problem,
                "attempts": [],
            }

        attempts_by_problem[problem.id]["attempts"].append(
            attempt
        )

    revision_problems = []

    for problem_id, data in attempts_by_problem.items():

        problem = data["problem"]
        problem_attempts = data["attempts"]

        latest_attempt = problem_attempts[0]

        successful_attempts = sum(
            1
            for attempt in problem_attempts
            if attempt.is_solved
        )

        interval, reason = _get_revision_interval(
            latest_attempt,
            successful_attempts,
        )

        next_review_at = (
            latest_attempt.attempted_at
            + timedelta(days=interval)
        )

        days_since_last_attempt = max(
            0,
            (
                plan_date
                - latest_attempt.attempted_at.date()
            ).days,
        )

        is_due = next_review_at.date() <= plan_date

        topic_names = db.scalars(
            select(Topic.name)
            .join(
                ProblemTopic,
                ProblemTopic.topic_id == Topic.id,
            )
            .where(
                ProblemTopic.problem_id == problem_id,
                Topic.name.not_in(EXCLUDED_TOPIC_NAMES),
            )
            .order_by(Topic.name)
        ).all()

        if not topic_names:
            continue

        revision_problems.append(
            {
                "problem_id": problem.id,
                "platform": problem.platform,
                "external_problem_id": problem.external_problem_id,
                "title": problem.title,
                "problem_url": problem.problem_url,
                "difficulty": problem.difficulty,
                "topic_names": topic_names,
                "is_solved": latest_attempt.is_solved,
                "last_attempted_at": latest_attempt.attempted_at,
                "days_since_last_attempt": days_since_last_attempt,
                "review_interval_days": interval,
                "next_review_at": next_review_at,
                "is_due": is_due,
                "revision_reason": reason,
            }
        )

    revision_problems.sort(
        key=lambda item: (
            not item["is_due"],
            item["next_review_at"],
            item["title"],
        )
    )

    revision_problems = revision_problems[:limit]

    due_count = sum(
        1
        for item in revision_problems
        if item["is_due"]
    )

    upcoming_count = (
        len(revision_problems) - due_count
    )

    return {
        "plan_date": plan_date,
        "total_revision_problems": len(revision_problems),
        "due_problems": due_count,
        "upcoming_problems": upcoming_count,
        "problems": revision_problems,
    }
