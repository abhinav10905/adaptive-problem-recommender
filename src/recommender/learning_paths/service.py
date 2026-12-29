
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from recommender.database.models import (
    CodingProblem,
    ProblemAttempt,
    ProblemTopic,
    Topic,
    TopicMastery,
)

from recommender.ai_agent.service import (
    build_user_difficulty_model,
    predict_topic_difficulty,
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
    "Binary Search": ["Arrays"],
    "Recursion": [],
    "Stack and Queue": ["Arrays"],
    "Trees": ["Linked Lists", "Recursion"],
    "Graph": ["Trees", "Recursion"],
    "Dynamic Programming": ["Arrays", "Trees", "Recursion"],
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
    "Binary Search": [
        "Binary Search",
        "Search Insert Position",
        "First Bad Version",
        "Sqrt(x)",
        "Search a 2D Matrix",
        "Find Peak Element",
        "Koko Eating Bananas",
        "Find Minimum in Rotated Sorted Array",
    ],
    "Recursion": [
        "Fibonacci Number",
        "Pow(x, n)",
        "Climbing Stairs",
        "Subsets",
        "Permutations",
        "Generate Parentheses",
        "Letter Combinations of a Phone Number",
    ],
    "Stack and Queue": [
        "Valid Parentheses",
        "Min Stack",
        "Implement Queue using Stacks",
        "Implement Stack using Queues",
        "Next Greater Element I",
        "Daily Temperatures",
        "Evaluate Reverse Polish Notation",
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
    "Graph": [
        "Number of Islands",
        "Clone Graph",
        "Course Schedule",
        "Rotting Oranges",
        "Number of Provinces",
        "Pacific Atlantic Water Flow",
        "Is Graph Bipartite?",
        "Redundant Connection",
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
    """Determine topic priority from its mastery score."""

    if mastery_score < 25:
        return "High"

    if mastery_score < 45:
        return "Medium"

    if mastery_score < 75:
        return "Developing"

    return "Low"


def _get_topic_order(
    topic_data: dict,
) -> list[str]:
    """
    Return a deterministic topic order that respects prerequisites.

    Topics with no prerequisites are considered first.
    Among currently available topics, lower mastery is prioritized.
    """

    ordered_names = []
    remaining_names = set(topic_data)

    while remaining_names:
        available = [
            name
            for name in remaining_names
            if all(
                prerequisite not in topic_data
                or prerequisite in ordered_names
                for prerequisite in TOPIC_PREREQUISITES.get(
                    name,
                    [],
                )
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

    return ordered_names


def _get_unlocked_topics(
    topic_data: dict,
) -> set[str]:
    """
    Determine which topics are unlocked.

    A prerequisite is considered satisfied when:
    - It does not exist in the current topic catalog, or
    - Its mastery score is at least 25.
    """

    unlocked_names = set()

    for name, data in topic_data.items():
        prerequisites = TOPIC_PREREQUISITES.get(
            name,
            [],
        )

        prerequisites_satisfied = all(
            prerequisite not in topic_data
            or topic_data[prerequisite]["mastery_score"] >= 25
            for prerequisite in prerequisites
        )

        if prerequisites_satisfied:
            unlocked_names.add(name)

    return unlocked_names


def _get_latest_problem_status(
    db: Session,
    user_id,
) -> dict:
    """
    Get the latest attempt status for every distinct problem.

    A problem is considered completed when its latest attempt
    is marked as solved.
    """

    attempts = db.execute(
        select(
            ProblemAttempt.problem_id,
            ProblemAttempt.is_solved,
        )
        .where(
            ProblemAttempt.user_id == user_id
        )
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

    return latest_status_by_problem


def _get_problem_ordering(topic_name: str):
    """
    Return deterministic problem ordering.

    Configured foundation problems appear first.
    Remaining problems are ordered alphabetically.

    Multi-topic problems are not penalized for belonging
    to multiple topics.
    """

    preferred_titles = FOUNDATION_PROBLEM_PRIORITIES.get(
        topic_name,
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

    return (
        title_priority.asc(),
        CodingProblem.title.asc(),
        CodingProblem.id.asc(),
    )


def _get_topic_problems(
    db: Session,
    topic: Topic,
) -> list[CodingProblem]:
    """Get all problems associated with a topic."""

    return db.scalars(
        select(CodingProblem)
        .join(
            ProblemTopic,
            ProblemTopic.problem_id == CodingProblem.id,
        )
        .where(
            ProblemTopic.topic_id == topic.id
        )
        .order_by(
            *_get_problem_ordering(topic.name)
        )
    ).all()


def _get_active_stage(
    candidate_rows: list[CodingProblem],
    solved_problem_ids: set,
) -> dict:
    """
    Find the first incomplete five-problem stage.

    Previously completed problems remain part of their stage.
    Unsolved problems are retained in the active stage.
    """

    if not candidate_rows:
        return {
            "stage_number": 1,
            "problems": [],
            "total": 0,
            "completed": 0,
            "progress": 0.0,
            "is_completed": False,
        }

    for start in range(
        0,
        len(candidate_rows),
        PROBLEMS_PER_TOPIC,
    ):
        batch = candidate_rows[
            start:start + PROBLEMS_PER_TOPIC
        ]

        completed = sum(
            1
            for problem in batch
            if problem.id in solved_problem_ids
        )

        if completed < len(batch):
            return {
                "stage_number": (
                    start // PROBLEMS_PER_TOPIC
                ) + 1,
                "problems": batch,
                "total": len(batch),
                "completed": completed,
                "progress": round(
                    completed / len(batch) * 100,
                    2,
                ),
                "is_completed": False,
            }

    final_stage_number = (
        (len(candidate_rows) - 1)
        // PROBLEMS_PER_TOPIC
    ) + 1

    final_stage_size = (
        len(candidate_rows)
        % PROBLEMS_PER_TOPIC
        or PROBLEMS_PER_TOPIC
    )

    return {
        "stage_number": final_stage_number,
        "problems": [],
        "total": final_stage_size,
        "completed": final_stage_size,
        "progress": 100.0,
        "is_completed": True,
    }


def _build_learning_path_problem(
    problem: CodingProblem,
    attempted_problem_ids: set,
    solved_problem_ids: set,
    recommendation_reason: str,
    is_preview: bool,
) -> LearningPathProblem:
    """Build a learning-path problem response."""

    return LearningPathProblem(
        problem_id=problem.id,
        platform=problem.platform,
        external_problem_id=problem.external_problem_id,
        title=problem.title,
        problem_url=problem.problem_url,
        difficulty=problem.difficulty,
        recommendation_reason=recommendation_reason,
        is_attempted=problem.id in attempted_problem_ids,
        is_completed=problem.id in solved_problem_ids,
        is_preview=is_preview,
    )


def get_personalized_learning_path(
    db: Session,
    user_id,
) -> LearningPathResponse:
    """
    Generate a personalized learning path.

    Features:
    - Topic prerequisite unlocking.
    - Independent topic mastery.
    - Multi-topic problem associations.
    - Foundation-first problem ordering.
    - Five-problem learning stages.
    - Completed problem tracking.
    - Locked topic previews.
    - Overall topic progress.
    """

    topics = db.scalars(
        select(Topic).order_by(Topic.name)
    ).all()

    topics = [
        topic
        for topic in topics
        if topic.name not in EXCLUDED_TOPIC_NAMES
    ]

    if not topics:
        return LearningPathResponse(
            total_topics=0,
            completed_topics=0,
            pending_topics=0,
            learning_path=[],
            message="No topics are currently available.",
        )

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

    latest_status_by_problem = _get_latest_problem_status(
        db,
        user_id,
    )

    attempted_problem_ids = set(
        latest_status_by_problem
    )

    solved_problem_ids = {
        problem_id
        for problem_id, is_solved in latest_status_by_problem.items()
        if is_solved
    }

    ai_model_bundle = build_user_difficulty_model(db, user_id)

    topic_data = {}

    for topic in topics:
        mastery = mastery_by_topic.get(topic.id)

        mastery_score = (
            float(mastery.mastery_score)
            if mastery
            else 0.0
        )

        accuracy = (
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
            difficulty, difficulty_reason = ai_choice
        else:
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

    unlocked_names = _get_unlocked_topics(
        topic_data
    )

    ordered_names = _get_topic_order(
        topic_data
    )

    learning_path = []

    for name in ordered_names:
        data = topic_data[name]
        topic = data["topic"]

        mastery_score = data["mastery_score"]

        is_unlocked = name in unlocked_names

        is_topic_completed = mastery_score >= 75

        stage_number = 1
        stage_total_problems = 0
        stage_completed_problems = 0
        stage_progress_percentage = 0.0
        is_stage_completed = False

        topic_problems = _get_topic_problems(
            db,
            topic,
        )

        total_topic_problems = len(
            topic_problems
        )

        completed_rows = [
            problem
            for problem in topic_problems
            if problem.id in solved_problem_ids
        ]

        total_completed_problems = len(
            completed_rows
        )

        overall_progress_percentage = (
            round(
                total_completed_problems
                / total_topic_problems * 100,
                2,
            )
            if total_topic_problems
            else 0.0
        )

        candidate_rows = [
            problem
            for problem in topic_problems
            if problem.difficulty == data["difficulty"]
        ]

        problems = []

        if is_unlocked:
            active_stage = _get_active_stage(
                candidate_rows,
                solved_problem_ids,
            )

            stage_number = active_stage["stage_number"]

            stage_total_problems = active_stage["total"]

            stage_completed_problems = active_stage["completed"]

            stage_progress_percentage = active_stage["progress"]

            is_stage_completed = active_stage["is_completed"]

            active_batch = active_stage["problems"]

            completed_ids = {
                problem.id
                for problem in completed_rows
            }

            # Show completed problems first, followed by
            # the current active stage's remaining problems.
            problem_rows = list(completed_rows)

            for problem in active_batch:
                if problem.id not in completed_ids:
                    problem_rows.append(problem)

            problems = [
                _build_learning_path_problem(
                    problem=problem,
                    attempted_problem_ids=attempted_problem_ids,
                    solved_problem_ids=solved_problem_ids,
                    recommendation_reason=(
                        "Previously completed."
                        if problem.id in solved_problem_ids
                        else data["difficulty_reason"]
                    ),
                    is_preview=False,
                )
                for problem in problem_rows
            ]

        else:
            preview_rows = candidate_rows[
                :PROBLEMS_PER_TOPIC
            ]

            problems = [
                _build_learning_path_problem(
                    problem=problem,
                    attempted_problem_ids=attempted_problem_ids,
                    solved_problem_ids=solved_problem_ids,
                    recommendation_reason=(
                        "Preview only. Complete the prerequisites "
                        "to unlock this topic."
                    ),
                    is_preview=True,
                )
                for problem in preview_rows
            ]

        prerequisites = TOPIC_PREREQUISITES.get(
            name,
            [],
        )

        if mastery_score < 25:
            recommendation_reason = (
                "Strengthen this topic before moving forward."
            )
        elif mastery_score < 75:
            recommendation_reason = (
                "Continue practicing to improve topic mastery."
            )
        else:
            recommendation_reason = (
                "Strong mastery. Continue with advanced practice."
            )

        learning_path.append(
            LearningPathTopic(
                topic_id=topic.id,
                topic_name=name,
                mastery_score=mastery_score,
                accuracy_percentage=data["accuracy"],
                priority=data["priority"],
                recommended_difficulty=data["difficulty"],
                prerequisites=prerequisites,
                is_unlocked=is_unlocked,
                recommendation_reason=recommendation_reason,
                problems=problems,
                stage_number=stage_number,
                stage_total_problems=stage_total_problems,
                stage_completed_problems=stage_completed_problems,
                stage_progress_percentage=stage_progress_percentage,
                is_stage_completed=is_stage_completed,
                is_topic_completed=is_topic_completed,
                total_topic_problems=total_topic_problems,
                total_completed_problems=total_completed_problems,
                overall_progress_percentage=overall_progress_percentage,
                total_recommended_problems=stage_total_problems,
                completed_problems=stage_completed_problems,
                progress_percentage=stage_progress_percentage,
            )
        )

    completed_topics = sum(
        1
        for data in topic_data.values()
        if data["mastery_score"] >= 75
    )

    total_topics = len(learning_path)

    return LearningPathResponse(
        total_topics=total_topics,
        completed_topics=completed_topics,
        pending_topics=total_topics - completed_topics,
        learning_path=learning_path,
        message="Your personalized learning path is ready.",
    )
