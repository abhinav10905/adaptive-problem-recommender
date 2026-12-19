
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from recommender.database.models import (
    CodingProblem,
    ProblemAttempt,
    ProblemTopic,
    Topic,
    TopicMastery,
)
from recommender.recommendations.service import (
    EXCLUDED_TOPIC_NAMES,
    _get_next_difficulty,
    _get_recent_performance,
)

from recommender.learning_paths.schemas import (
    LearningPathProblem,
    LearningPathResponse,
    LearningPathTopic,
)


TOPIC_PREREQUISITES = {
    "Arrays": [],
    "Strings": ["Arrays"],
    "Linked Lists": ["Arrays"],
    "Trees": ["Linked Lists"],
    "Dynamic Programming": ["Arrays", "Trees"],
}

PROBLEMS_PER_TOPIC = 5


FOUNDATION_PROBLEM_PRIORITIES = {
    "Arrays": [
        "Two Sum",
        "Contains Duplicate",
        "Best Time to Buy and Sell Stock",
        "Move Zeroes",
        "Maximum Subarray",
        "Product of Array Except Self",
        "Container With Most Water",
        "Maximum Product Subarray",
        "Subarray Sum Equals K",
    ],
    "Strings": [
        "Valid Anagram",
        "Ransom Note",
        "Reverse String",
        "First Unique Character in a String",
        "Longest Common Prefix",
        "Is Subsequence",
        "Longest Substring Without Repeating Characters",
    ],
    "Linked Lists": [
        "Middle of the Linked List",
        "Linked List Cycle",
        "Merge Two Sorted Lists",
        "Reverse Linked List",
        "Remove Linked List Elements",
        "Intersection of Two Linked Lists",
        "Convert Binary Number in a Linked List to Integer",
    ],
    "Trees": [
        "Maximum Depth of Binary Tree",
        "Same Tree",
        "Invert Binary Tree",
        "Symmetric Tree",
        "Path Sum",
        "Binary Tree Inorder Traversal",
        "Diameter of Binary Tree",
    ],
    "Dynamic Programming": [
        "Fibonacci Number",
        "Climbing Stairs",
        "Min Cost Climbing Stairs",
        "Pascal's Triangle",
        "House Robber",
        "House Robber II",
        "Coin Change",
        "Longest Increasing Subsequence",
    ],
}


def _get_priority(mastery_score: float) -> str:
    if mastery_score < 25:
        return "High"
    if mastery_score < 45:
        return "Medium"
    if mastery_score < 75:
        return "Developing"
    return "Low"


def get_personalized_learning_path(
    db: Session,
    user_id,
) -> LearningPathResponse:

    topics = db.scalars(
        select(Topic).order_by(Topic.name)
    ).all()

    topics = [
        topic for topic in topics
        if topic.name not in EXCLUDED_TOPIC_NAMES
    ]

    mastery_records = db.scalars(
        select(TopicMastery).where(
            TopicMastery.user_id == user_id
        )
    ).all()

    mastery_by_topic = {
        record.topic_id: record
        for record in mastery_records
    }

    topic_by_name = {
        topic.name: topic
        for topic in topics
    }

    # Load attempts newest first and retain the latest status.
    attempts = db.execute(
        select(
            ProblemAttempt.problem_id,
            ProblemAttempt.is_solved,
            ProblemAttempt.attempted_at,
        )
        .where(ProblemAttempt.user_id == user_id)
        .order_by(
            ProblemAttempt.attempted_at.desc(),
            ProblemAttempt.id.desc(),
        )
    ).all()

    latest_status_by_problem = {}

    for attempt in attempts:
        if attempt.problem_id not in latest_status_by_problem:
            latest_status_by_problem[attempt.problem_id] = bool(
                attempt.is_solved
            )

    attempted_problem_ids = set(latest_status_by_problem)

    solved_problem_ids = {
        problem_id
        for problem_id, is_solved in latest_status_by_problem.items()
        if is_solved
    }

    # Count how many topics each problem belongs to.
    topic_count_subquery = (
        select(
            ProblemTopic.problem_id.label("problem_id"),
            func.count(ProblemTopic.topic_id).label("topic_count"),
        )
        .group_by(ProblemTopic.problem_id)
        .subquery()
    )

    topic_data = {}

    for topic in topics:
        mastery = mastery_by_topic.get(topic.id)

        mastery_score = (
            float(mastery.mastery_score) if mastery else 0.0
        )

        accuracy = (
            float(mastery.accuracy_percentage) if mastery else 0.0
        )

        recent = _get_recent_performance(
            db,
            user_id,
            topic.id,
        )

        difficulty, difficulty_reason = _get_next_difficulty(
            mastery_score,
            recent["recent_accuracy_percentage"],
            recent["recent_attempts"],
        )

        topic_data[topic.name] = {
            "topic": topic,
            "mastery_score": mastery_score,
            "accuracy": accuracy,
            "difficulty": difficulty,
            "difficulty_reason": difficulty_reason,
            "priority": _get_priority(mastery_score),
        }

    # Unlock topics when prerequisites reach mastery >= 25.
    unlocked_names = set()

    for name, data in topic_data.items():
        prerequisites = TOPIC_PREREQUISITES.get(name, [])

        if all(
            prerequisite not in topic_by_name
            or topic_data[prerequisite]["mastery_score"] >= 25
            for prerequisite in prerequisites
        ):
            unlocked_names.add(name)

    # Build learning order while respecting prerequisites.
    ordered_names = []
    remaining_names = set(topic_data)

    while remaining_names:
        available = [
            name for name in remaining_names
            if all(
                prerequisite not in topic_by_name
                or prerequisite in ordered_names
                for prerequisite in TOPIC_PREREQUISITES.get(name, [])
            )
        ]

        if not available:
            available = list(remaining_names)

        available.sort(
            key=lambda name: (
                topic_data[name]["mastery_score"],
                name,
            )
        )

        selected = available[0]
        ordered_names.append(selected)
        remaining_names.remove(selected)

    learning_path = []

    for name in ordered_names:
        data = topic_data[name]
        topic = data["topic"]

        problems = []

        stage_number = 1
        stage_total_problems = 0
        stage_completed_problems = 0
        stage_progress_percentage = 0.0

        is_stage_completed = False
        is_topic_completed = data["mastery_score"] >= 75

        total_topic_problems = 0
        total_completed_problems = 0
        overall_progress_percentage = 0.0

        preferred_titles = FOUNDATION_PROBLEM_PRIORITIES.get(
            name,
            [],
        )

        title_priority = case(
            {
                title: index
                for index, title in enumerate(preferred_titles)
            },
            value=CodingProblem.title,
            else_=len(preferred_titles),
        )

        base_query = (
            select(CodingProblem)
            .join(
                ProblemTopic,
                ProblemTopic.problem_id == CodingProblem.id,
            )
            .outerjoin(
                topic_count_subquery,
                topic_count_subquery.c.problem_id == CodingProblem.id,
            )
            .where(ProblemTopic.topic_id == topic.id)
        )

        ordering = (
            title_priority.asc(),
            func.coalesce(
                topic_count_subquery.c.topic_count,
                0,
            ).asc(),
            CodingProblem.title.asc(),
        )

        # Count all problems, even when a topic is locked.
        total_topic_problems = db.scalar(
            select(func.count()).select_from(
                base_query.subquery()
            )
        ) or 0

        # Count completed problems across all difficulties.
        completed_rows = []

        if solved_problem_ids:
            completed_rows = db.scalars(
                base_query
                .where(
                    CodingProblem.id.in_(solved_problem_ids)
                )
                .order_by(*ordering)
            ).all()

        total_completed_problems = len(completed_rows)

        overall_progress_percentage = (
            round(
                total_completed_problems
                / total_topic_problems * 100,
                2,
            )
            if total_topic_problems
            else 0.0
        )

        # Load problems at the currently recommended difficulty.
        candidate_rows = db.scalars(
            base_query
            .where(
                CodingProblem.difficulty == data["difficulty"]
            )
            .order_by(*ordering)
        ).all()

        if name in unlocked_names:

            # Find the first stage that is not completely solved.
            active_batch = []

            for start in range(
                0,
                len(candidate_rows),
                PROBLEMS_PER_TOPIC,
            ):
                batch = candidate_rows[
                    start:start + PROBLEMS_PER_TOPIC
                ]

                if not all(
                    problem.id in solved_problem_ids
                    for problem in batch
                ):
                    active_batch = batch
                    stage_number = (
                        start // PROBLEMS_PER_TOPIC
                    ) + 1
                    break

            # If every candidate is solved, report the last completed stage.
            if not active_batch and candidate_rows:
                stage_number = (
                    (len(candidate_rows) - 1)
                    // PROBLEMS_PER_TOPIC
                ) + 1

                stage_total_problems = min(
                    PROBLEMS_PER_TOPIC,
                    len(candidate_rows) % PROBLEMS_PER_TOPIC
                    or PROBLEMS_PER_TOPIC,
                )

                stage_completed_problems = stage_total_problems
                stage_progress_percentage = 100.0
                is_stage_completed = True

            stage_total_problems = (
                stage_total_problems
                if is_stage_completed
                else len(active_batch)
            )

            if not is_stage_completed:
                stage_completed_problems = sum(
                    1
                    for problem in active_batch
                    if problem.id in solved_problem_ids
                )

                if stage_total_problems:
                    stage_progress_percentage = round(
                        stage_completed_problems
                        / stage_total_problems * 100,
                        2,
                    )

            completed_ids = {
                problem.id for problem in completed_rows
            }

            # Keep completed history visible and add the active stage.
            problem_rows = completed_rows + [
                problem
                for problem in active_batch
                if problem.id not in completed_ids
            ]

            problems = [
                LearningPathProblem(
                    problem_id=problem.id,
                    platform=problem.platform,
                    external_problem_id=problem.external_problem_id,
                    title=problem.title,
                    problem_url=problem.problem_url,
                    difficulty=problem.difficulty,
                    recommendation_reason=(
                        "Previously completed."
                        if problem.id in solved_problem_ids
                        else data["difficulty_reason"]
                    ),
                    is_attempted=problem.id in attempted_problem_ids,
                    is_completed=problem.id in solved_problem_ids,
                    is_preview=False,
                )
                for problem in problem_rows
            ]

        else:
            # Locked topics show a preview of their first five problems.
            preview_rows = candidate_rows[:PROBLEMS_PER_TOPIC]

            problems = [
                LearningPathProblem(
                    problem_id=problem.id,
                    platform=problem.platform,
                    external_problem_id=problem.external_problem_id,
                    title=problem.title,
                    problem_url=problem.problem_url,
                    difficulty=problem.difficulty,
                    recommendation_reason=(
                        "Preview only. Complete the prerequisites "
                        "to unlock this topic."
                    ),
                    is_attempted=problem.id in attempted_problem_ids,
                    is_completed=problem.id in solved_problem_ids,
                    is_preview=True,
                )
                for problem in preview_rows
            ]

        prerequisites = TOPIC_PREREQUISITES.get(name, [])

        learning_path.append(
            LearningPathTopic(
                topic_id=topic.id,
                topic_name=name,
                mastery_score=data["mastery_score"],
                accuracy_percentage=data["accuracy"],
                priority=data["priority"],
                recommended_difficulty=data["difficulty"],
                prerequisites=prerequisites,
                is_unlocked=name in unlocked_names,
                recommendation_reason=(
                    "Strengthen this topic before moving forward."
                    if data["mastery_score"] < 25
                    else "Continue practicing to improve topic mastery."
                    if data["mastery_score"] < 75
                    else "Strong mastery. Continue with advanced practice."
                ),
                problems=problems,

                # Current stage metrics
                stage_number=stage_number,
                stage_total_problems=stage_total_problems,
                stage_completed_problems=stage_completed_problems,
                stage_progress_percentage=stage_progress_percentage,
                is_stage_completed=is_stage_completed,

                # Topic completion
                is_topic_completed=is_topic_completed,

                # Overall topic metrics
                total_topic_problems=total_topic_problems,
                total_completed_problems=total_completed_problems,
                overall_progress_percentage=overall_progress_percentage,

                # Backward-compatible fields
                total_recommended_problems=stage_total_problems,
                completed_problems=stage_completed_problems,
                progress_percentage=stage_progress_percentage,
            )
        )

    completed_topics = sum(
        1 for data in topic_data.values()
        if data["mastery_score"] >= 75
    )

    total_topics = len(learning_path)

    return LearningPathResponse(
        total_topics=total_topics,
        completed_topics=completed_topics,
        pending_topics=total_topics - completed_topics,
        learning_path=learning_path,
        message=(
            "Your personalized learning path is ready."
            if total_topics
            else "No topics are currently available."
        ),
    )
