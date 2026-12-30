
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import (
    CodingProblem,
    ProblemAttempt,
    ProblemTopic,
    Topic,
    TopicMastery,
    UserPreference,
)

from recommender.ai_agent.service import (
    build_user_difficulty_model,
    predict_topic_difficulty,
    get_user_solved_problem_ids,
)

from recommender.recommendations.service import (
    _get_next_difficulty,
    _get_recent_performance,
)


EXCLUDED_TOPIC_NAMES = {
    "Admin Permission Test",
}

DEFAULT_DAILY_GOAL_MINUTES = 60
DEFAULT_PROBLEM_TIME_MINUTES = 25
MAX_DAILY_PROBLEMS = 20


def generate_daily_plan(
    db: Session,
    user_id: UUID,
    plan_date: date | None = None,
) -> dict:

    plan_date = plan_date or date.today()

    preferences = db.scalar(
        select(UserPreference).where(
            UserPreference.user_id == user_id
        )
    )

    daily_goal = (
        preferences.daily_goal_minutes
        if preferences
        else DEFAULT_DAILY_GOAL_MINUTES
    )

    daily_goal = max(1, daily_goal)

    # Use the same confirmed solved-history rules as the Problem Explorer.
    # Unsolved attempts remain eligible for another practice session.
    solved_problem_ids = get_user_solved_problem_ids(db, user_id)

    topics = db.scalars(
        select(Topic)
        .where(
            Topic.name.not_in(EXCLUDED_TOPIC_NAMES)
        )
        .order_by(Topic.name)
    ).all()

    ai_model_bundle = build_user_difficulty_model(db, user_id)

    topic_queues = []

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

        recent = _get_recent_performance(
            db,
            user_id,
            topic.id,
        )

        ai_choice = predict_topic_difficulty(
            ai_model_bundle,
            mastery_score,
        )
        if ai_choice is not None:
            difficulty, reason = ai_choice
        else:
            difficulty, reason = _get_next_difficulty(
                mastery_score,
                recent["recent_accuracy_percentage"],
                recent["recent_attempts"],
            )

        priority = (
            (100 - mastery_score)
            + (
                100
                - recent["recent_accuracy_percentage"]
            ) * 0.25
        )

        problems = db.scalars(
            select(CodingProblem)
            .join(
                ProblemTopic,
                ProblemTopic.problem_id == CodingProblem.id,
            )
            .where(
                ProblemTopic.topic_id == topic.id,
                CodingProblem.difficulty == difficulty,
            )
            .order_by(CodingProblem.title.asc())
        ).all()

        problems = [
            problem
            for problem in problems
            if problem.id not in solved_problem_ids
        ][:MAX_DAILY_PROBLEMS]

        topic_queues.append(
            {
                "topic": topic,
                "difficulty": difficulty,
                "reason": reason,
                "priority": priority,
                "problems": problems,
                "position": 0,
            }
        )

    # Give higher-priority topics the first opportunity,
    # then distribute problems in rounds across topics.
    topic_queues.sort(
        key=lambda item: item["priority"],
        reverse=True,
    )

    recent_time = db.scalar(
        select(ProblemAttempt.time_taken_minutes)
        .where(
            ProblemAttempt.user_id == user_id,
            ProblemAttempt.time_taken_minutes.is_not(None),
        )
        .order_by(
            ProblemAttempt.attempted_at.desc()
        )
        .limit(1)
    )

    estimated_time = (
        max(5, int(recent_time))
        if recent_time is not None
        else DEFAULT_PROBLEM_TIME_MINUTES
    )

    selected_problems = []
    selected_problem_ids = set()
    total_minutes = 0

    # Round-robin selection: one problem per topic per round.
    while (
        total_minutes + estimated_time <= daily_goal
        and len(selected_problems) < MAX_DAILY_PROBLEMS
    ):

        added_in_round = False

        for item in topic_queues:

            if total_minutes + estimated_time > daily_goal:
                break

            if len(selected_problems) >= MAX_DAILY_PROBLEMS:
                break

            position = item["position"]
            problems = item["problems"]

            if position >= len(problems):
                continue

            problem = problems[position]
            item["position"] += 1

            if problem.id in selected_problem_ids:
                continue

            topic = item["topic"]

            selected_problems.append(
                {
                    "problem_id": problem.id,
                    "platform": problem.platform,
                    "external_problem_id": problem.external_problem_id,
                    "title": problem.title,
                    "problem_url": problem.problem_url,
                    "difficulty": problem.difficulty,
                    "topic_id": topic.id,
                    "topic_name": topic.name,
                    "estimated_time_minutes": estimated_time,
                    "recommendation_reason": item["reason"],
                }
            )

            selected_problem_ids.add(problem.id)
            total_minutes += estimated_time
            added_in_round = True

        if not added_in_round:
            break

    message = (
        "Your daily learning plan is ready."
        if selected_problems
        else (
            "No suitable problems are currently available. "
            "Try again after more problems are added to the library."
        )
    )

    return {
        "plan_date": plan_date,
        "daily_goal_minutes": daily_goal,
        "total_estimated_minutes": total_minutes,
        "total_problems": len(selected_problems),
        "problems": selected_problems,
        "message": message,
    }
