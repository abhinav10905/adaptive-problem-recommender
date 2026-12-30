
from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from recommender.ai_agent.service import (
    build_user_difficulty_model,
    predict_topic_difficulty,
    get_user_solved_problem_ids,
)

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


FOUNDATION_PROBLEM_PRIORITIES = {
    "Arrays": [
        "Two Sum",
        "Contains Duplicate",
        "Best Time to Buy and Sell Stock",
        "Maximum Subarray",
        "Product of Array Except Self",
        "Container With Most Water",
        "Maximum Product Subarray",
        "Subarray Sum Equals K",
    ],
    "Strings": [
        "Valid Anagram",
        "Valid Palindrome",
        "Longest Common Prefix",
        "Roman to Integer",
        "Find the Index of the First Occurrence in a String",
        "Longest Substring Without Repeating Characters",
        "Group Anagrams",
    ],
    "Linked Lists": [
        "Reverse Linked List",
        "Merge Two Sorted Lists",
        "Linked List Cycle",
        "Middle of the Linked List",
        "Remove Nth Node From End of List",
        "Reorder List",
    ],
    "Binary Search": [
        "Binary Search",
        "Search Insert Position",
        "Guess Number Higher or Lower",
        "First Bad Version",
        "Find First and Last Position of Element in Sorted Array",
        "Search in Rotated Sorted Array",
        "Find Minimum in Rotated Sorted Array",
    ],
    "Recursion": [
        "Fibonacci Number",
        "Pow(x, n)",
        "Subsets",
        "Permutations",
        "Combination Sum",
        "Generate Parentheses",
    ],
    "Stack and Queue": [
        "Valid Parentheses",
        "Min Stack",
        "Implement Queue using Stacks",
        "Implement Stack using Queues",
        "Evaluate Reverse Polish Notation",
        "Daily Temperatures",
        "Next Greater Element I",
    ],
    "Trees": [
        "Maximum Depth of Binary Tree",
        "Same Tree",
        "Invert Binary Tree",
        "Symmetric Tree",
        "Path Sum",
        "Binary Tree Inorder Traversal",
        "Binary Tree Level Order Traversal",
        "Validate Binary Search Tree",
    ],
    "Graph": [
        "Find if Path Exists in Graph",
        "Flood Fill",
        "Number of Islands",
        "Rotting Oranges",
        "Clone Graph",
        "Course Schedule",
        "Pacific Atlantic Water Flow",
    ],
    "Dynamic Programming": [
        "Fibonacci Number",
        "Climbing Stairs",
        "Min Cost Climbing Stairs",
        "House Robber",
        "Maximum Subarray",
        "Coin Change",
        "Longest Increasing Subsequence",
        "Unique Paths",
    ],
}


def _validate_limit(limit: int, maximum: int = 100) -> int:
    """Validate a recommendation result limit."""

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if limit < 1 or limit > maximum:
        raise ValueError(
            f"Limit must be between 1 and {maximum}."
        )

    return limit


def _normalize_datetime(value: datetime) -> datetime:
    """Normalize datetimes to timezone-aware UTC."""

    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def _get_foundation_ranks(topic_name: str) -> dict[str, int]:
    titles = FOUNDATION_PROBLEM_PRIORITIES.get(
        topic_name,
        [],
    )

    return {
        title.casefold(): index
        for index, title in enumerate(titles)
    }


def _get_learning_stage(
    mastery_score: float,
    recent_accuracy: float,
    recent_attempts: int,
) -> str:
    """Determine the learner's current progression stage."""

    if recent_attempts < MIN_ATTEMPTS_FOR_ADJUSTMENT:
        return "foundation"

    if mastery_score < 25 or recent_accuracy < 40:
        return "foundation"

    if mastery_score < 50 or recent_accuracy < 70:
        return "developing"

    if mastery_score < 75 or recent_accuracy < 80:
        return "proficient"

    return "advanced"


def _get_adaptive_priority(
    problem: CodingProblem,
    foundation_ranks: dict[str, int],
    learning_stage: str,
) -> tuple[int, int, str]:
    """Rank candidates according to the learner's progression stage."""

    title = problem.title.casefold()

    foundation_rank = foundation_ranks.get(title)

    if foundation_rank is None:
        if learning_stage == "advanced":
            return (0, 0, title)

        if learning_stage == "proficient":
            return (1, 0, title)

        if learning_stage == "developing":
            return (2, 0, title)

        return (1, 0, title)

    if learning_stage == "foundation":
        return (
            0,
            foundation_rank,
            title,
        )

    if learning_stage == "developing":
        if foundation_rank >= 3:
            return (
                0,
                foundation_rank,
                title,
            )

        return (
            1,
            foundation_rank,
            title,
        )

    if learning_stage == "proficient":
        if foundation_rank >= 5:
            return (
                0,
                foundation_rank,
                title,
            )

        if foundation_rank >= 3:
            return (
                2,
                foundation_rank,
                title,
            )

        return (
            3,
            foundation_rank,
            title,
        )

    if foundation_rank >= 5:
        return (
            1,
            -foundation_rank,
            title,
        )

    return (
        2,
        -foundation_rank,
        title,
    )


def _rank_recommended_problems(
    problems: list[CodingProblem],
    topic_name: str,
    mastery_score: float = 0.0,
    recent_accuracy: float = 0.0,
    recent_attempts: int = 0,
) -> list[CodingProblem]:
    """Apply stage-aware ranking to eligible candidates."""

    learning_stage = _get_learning_stage(
        mastery_score=mastery_score,
        recent_accuracy=recent_accuracy,
        recent_attempts=recent_attempts,
    )

    foundation_ranks = _get_foundation_ranks(
        topic_name
    )

    return sorted(
        problems,
        key=lambda problem: _get_adaptive_priority(
            problem=problem,
            foundation_ranks=foundation_ranks,
            learning_stage=learning_stage,
        ),
    )


def _get_next_difficulty(
    mastery_score: float,
    recent_accuracy: float,
    recent_attempts: int,
) -> tuple[str, str]:
    """Select the next problem difficulty."""

    if recent_attempts < MIN_ATTEMPTS_FOR_ADJUSTMENT:
        return (
            "Easy",
            "Not enough recent practice. Build a foundation first.",
        )

    if recent_accuracy < 40:
        return (
            "Easy",
            "Recent accuracy is low. Strengthen the fundamentals.",
        )

    if mastery_score < 25:
        return (
            "Easy",
            "Topic mastery is still developing. Continue with foundational problems.",
        )

    if mastery_score >= 75 and recent_accuracy >= 80:
        return (
            "Hard",
            "Strong topic mastery and consistently good recent accuracy.",
        )

    if mastery_score >= 45 and recent_accuracy >= 70:
        return (
            "Medium",
            "Good understanding. Medium difficulty will help strengthen your skills.",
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
    Calculate recent performance using the latest attempt
    for each distinct problem in the selected topic.
    """

    rows = db.execute(
        select(
            ProblemAttempt.problem_id,
            ProblemAttempt.is_solved,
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
            latest_by_problem[row.problem_id] = bool(
                row.is_solved
            )

            if len(latest_by_problem) >= RECENT_ATTEMPT_LIMIT:
                break

    total = len(latest_by_problem)

    solved = sum(
        latest_by_problem.values()
    )

    accuracy = (
        (solved / total) * 100
        if total
        else 0.0
    )

    return {
        "recent_attempts": total,
        "recent_solved": solved,
        "recent_accuracy_percentage": round(
            accuracy,
            2,
        ),
    }


def get_difficulty_recommendations(
    db: Session,
    user_id: UUID,
    topic_id: UUID | None = None,
    limit: int = RECOMMENDATION_LIMIT,
) -> list[dict]:
    """Generate personalized multi-topic recommendations."""

    limit = _validate_limit(limit)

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

    if not topics:
        return []

    # Exclude confirmed solved problems, but keep previously attempted
    # unsolved problems available for further practice.
    solved_problem_ids = get_user_solved_problem_ids(db, user_id)

    # Fit at most one per-user model for this recommendation request.
    ai_model_bundle = build_user_difficulty_model(db, user_id)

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

        problem_query = (
            select(CodingProblem)
            .join(
                ProblemTopic,
                ProblemTopic.problem_id == CodingProblem.id,
            )
            .where(
                ProblemTopic.topic_id == topic.id,
                CodingProblem.difficulty == difficulty,
            )
            .distinct()
        )

        problems = [
            problem
            for problem in db.scalars(problem_query).all()
            if problem.id not in solved_problem_ids
        ]

        ranked_problems = _rank_recommended_problems(
            problems=problems,
            topic_name=topic.name,
            mastery_score=mastery_score,
            recent_accuracy=recent[
                "recent_accuracy_percentage"
            ],
            recent_attempts=recent["recent_attempts"],
        )

        ranked_problems = ranked_problems[:limit]

        recommendations.append({
            "topic_id": topic.id,
            "topic_name": topic.name,
            "mastery_score": round(
                mastery_score,
                2,
            ),
            "accuracy_percentage": round(
                accuracy_percentage,
                2,
            ),
            **recent,
            "recommended_difficulty": difficulty,
            "recommendation_reason": reason,
            "problems": ranked_problems,
        })

    return recommendations


def _get_revision_interval(
    latest_attempt: ProblemAttempt,
    successful_attempts: int,
) -> tuple[int, str]:
    """Calculate the next revision interval."""

    if not latest_attempt.is_solved:
        return (
            1,
            "This problem was not solved. Review the concept and try again tomorrow.",
        )

    interval_index = min(
        max(successful_attempts - 1, 0),
        len(REVISION_INTERVALS) - 1,
    )

    interval = REVISION_INTERVALS[interval_index]

    return (
        interval,
        (
            "This problem was solved successfully. "
            f"Review it after {interval} day(s)."
        ),
    )


def _get_revision_priority(
    is_due: bool,
    overdue_days: int,
    unsuccessful_attempts: int,
    weakest_topic_mastery: float,
) -> float:
    """Calculate an internal revision priority score."""

    due_score = 1000 if is_due else 0
    overdue_score = overdue_days * 10
    failure_score = unsuccessful_attempts * 5

    mastery_score = (
        (100 - weakest_topic_mastery) * 0.1
    )

    return round(
        due_score
        + overdue_score
        + failure_score
        + mastery_score,
        2,
    )


def get_revision_recommendations(
    db: Session,
    user_id: UUID,
    plan_date: date | None = None,
    limit: int = DEFAULT_REVISION_LIMIT,
) -> dict:
    """Generate personalized spaced-repetition recommendations."""

    limit = _validate_limit(limit)

    plan_date = (
        plan_date
        or datetime.now(timezone.utc).date()
    )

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

        consecutive_successes = 0

        for attempt in problem_attempts:
            if not attempt.is_solved:
                break

            consecutive_successes += 1

        unsuccessful_attempts = sum(
            1
            for attempt in problem_attempts
            if not attempt.is_solved
        )

        interval, reason = _get_revision_interval(
            latest_attempt,
            consecutive_successes,
        )

        latest_attempt_at = _normalize_datetime(
            latest_attempt.attempted_at
        )

        next_review_at = (
            latest_attempt_at
            + timedelta(days=interval)
        )

        days_since_last_attempt = max(
            0,
            (
                plan_date - latest_attempt_at.date()
            ).days,
        )

        is_due = (
            next_review_at.date() <= plan_date
        )

        overdue_days = max(
            0,
            (
                plan_date - next_review_at.date()
            ).days,
        )

        topic_rows = db.execute(
            select(
                Topic.name,
                TopicMastery.mastery_score,
            )
            .join(
                ProblemTopic,
                ProblemTopic.topic_id == Topic.id,
            )
            .outerjoin(
                TopicMastery,
                and_(
                    TopicMastery.topic_id == Topic.id,
                    TopicMastery.user_id == user_id,
                ),
            )
            .where(
                ProblemTopic.problem_id == problem_id,
                Topic.name.not_in(EXCLUDED_TOPIC_NAMES),
            )
            .order_by(Topic.name)
        ).all()

        if not topic_rows:
            continue

        topic_names = [
            row.name
            for row in topic_rows
        ]

        topic_mastery_scores = [
            float(row.mastery_score)
            if row.mastery_score is not None
            else 0.0
            for row in topic_rows
        ]

        weakest_topic_mastery = min(
            topic_mastery_scores
        )

        priority_score = _get_revision_priority(
            is_due=is_due,
            overdue_days=overdue_days,
            unsuccessful_attempts=unsuccessful_attempts,
            weakest_topic_mastery=weakest_topic_mastery,
        )

        if is_due:
            if overdue_days > 0:
                reason += (
                    f" This review is {overdue_days} day(s) overdue."
                )
            else:
                reason += " This review is due."

        if unsuccessful_attempts > 0:
            reason += (
                " Previous unsuccessful attempts: "
                f"{unsuccessful_attempts}."
            )

        reason += (
            " Lowest associated topic mastery: "
            f"{weakest_topic_mastery:.2f}%."
        )

        revision_problems.append({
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
            "_priority_score": priority_score,
        })

    revision_problems.sort(
        key=lambda item: (
            -item["_priority_score"],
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

    for item in revision_problems:
        item.pop("_priority_score", None)

    return {
        "plan_date": plan_date,
        "total_revision_problems": len(revision_problems),
        "due_problems": due_count,
        "upcoming_problems": upcoming_count,
        "problems": revision_problems,
    }
