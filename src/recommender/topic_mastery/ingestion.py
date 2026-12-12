
from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import (
    CodingProblem,
    ProblemTopic,
    Topic,
)
from recommender.integrations.codeforces.client import (
    fetch_problems,
)
from recommender.integrations.leetcode.client import (
    fetch_problems as fetch_leetcode_problems,
)


# Match only specific, recognized Codeforces tags.
TOPIC_TAG_MAPPING = {
    "arrays": "Arrays",
    "array": "Arrays",
    "strings": "Strings",
    "string": "Strings",
    "trees": "Trees",
    "tree": "Trees",
    "dp": "Dynamic Programming",
    "dynamic programming": "Dynamic Programming",
    "linked list": "Linked Lists",
    "linked lists": "Linked Lists",
}


# Match LeetCode tags to existing shared topics.
LEETCODE_TOPIC_TAG_MAPPING = {
    "array": "Arrays",
    "string": "Strings",
    "tree": "Trees",
    "dynamic programming": "Dynamic Programming",
    "linked list": "Linked Lists",
}


def get_difficulty(rating: int) -> str:
    """Convert a Codeforces rating into project difficulty."""

    if rating <= 1200:
        return "Easy"

    if rating <= 1800:
        return "Medium"

    return "Hard"


def sync_codeforces_problems(
    db: Session,
    dry_run: bool = True,
) -> dict:
    """
    Import rated Codeforces problems into the shared catalogue.

    By default, this function only previews the import.
    Set dry_run=False to save the problems.
    """

    problems = fetch_problems()

    topics = db.scalars(select(Topic)).all()

    topics_by_name = {
        topic.name.strip().lower(): topic
        for topic in topics
    }

    existing_ids = set(
        db.scalars(
            select(CodingProblem.external_problem_id).where(
                CodingProblem.platform == "codeforces"
            )
        ).all()
    )

    seen_ids = set()

    created = 0
    skipped_existing = 0
    skipped_unrated = 0
    skipped_invalid = 0
    topic_associations = 0

    for item in problems:
        contest_id = item.get("contestId")
        problem_index = item.get("index")
        title = item.get("name")
        rating = item.get("rating")

        # Skip records without essential problem information.
        if (
            contest_id is None
            or not problem_index
            or not title
            or not str(title).strip()
        ):
            skipped_invalid += 1
            continue

        external_id = f"{contest_id}-{problem_index}"

        # Avoid importing existing or repeated problems.
        if external_id in existing_ids or external_id in seen_ids:
            skipped_existing += 1
            continue

        seen_ids.add(external_id)

        # Unrated problems cannot be assigned a difficulty.
        if rating is None:
            skipped_unrated += 1
            continue

        # Validate the rating before assigning difficulty.
        try:
            rating = int(rating)

            if rating <= 0:
                skipped_unrated += 1
                continue

        except (TypeError, ValueError):
            skipped_unrated += 1
            continue

        # Match only topics that already exist in the database.
        matched_topics = {}

        for tag in item.get("tags") or []:
            if not isinstance(tag, str):
                continue

            topic_name = TOPIC_TAG_MAPPING.get(
                tag.strip().lower()
            )

            if topic_name:
                topic = topics_by_name.get(
                    topic_name.lower()
                )

                if topic:
                    matched_topics[topic.id] = topic

        # Prepare the shared catalogue problem.
        problem = CodingProblem(
            platform="codeforces",
            external_problem_id=external_id,
            title=str(title).strip()[:255],
            problem_url=(
                "https://codeforces.com/problemset/problem/"
                f"{contest_id}/{problem_index}"
            ),
            difficulty=get_difficulty(rating),
        )

        # Associate the problem with its matching topics.
        for topic in matched_topics.values():
            problem.problem_topics.append(
                ProblemTopic(topic_id=topic.id)
            )
            topic_associations += 1

        # Save only when dry_run is explicitly disabled.
        if not dry_run:
            db.add(problem)

        created += 1

    # Commit all imported problems together.
    if not dry_run:
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

    return {
        "platform": "codeforces",
        "total_fetched": len(problems),
        "new_problems": created,
        "skipped_existing": skipped_existing,
        "skipped_unrated": skipped_unrated,
        "skipped_invalid": skipped_invalid,
        "topic_associations": topic_associations,
        "dry_run": dry_run,
    }


def sync_leetcode_problems(
    db: Session,
    dry_run: bool = True,
) -> dict:
    """
    Import free LeetCode problems into the shared catalogue.

    By default, this function only previews the import.
    Set dry_run=False to save the problems.
    """

    problems = fetch_leetcode_problems()

    topics = db.scalars(select(Topic)).all()

    topics_by_name = {
        topic.name.strip().lower(): topic
        for topic in topics
    }

    existing_ids = set(
        db.scalars(
            select(CodingProblem.external_problem_id).where(
                CodingProblem.platform == "leetcode"
            )
        ).all()
    )

    seen_ids = set()

    created = 0
    skipped_existing = 0
    skipped_premium = 0
    skipped_invalid = 0
    topic_associations = 0

    for item in problems:
        external_id = item.get("frontendQuestionId")
        title = item.get("title")
        slug = item.get("titleSlug")
        difficulty = item.get("difficulty")

        # Validate essential problem information.
        if (
            not external_id
            or not title
            or not str(title).strip()
            or not slug
            or difficulty not in ("Easy", "Medium", "Hard")
        ):
            skipped_invalid += 1
            continue

        external_id = str(external_id).strip()

        # Avoid importing existing or repeated problems.
        if external_id in existing_ids or external_id in seen_ids:
            skipped_existing += 1
            continue

        seen_ids.add(external_id)

        # Import free problems only.
        if item.get("paidOnly") is True:
            skipped_premium += 1
            continue

        # Match LeetCode tags to existing shared topics.
        matched_topics = {}

        for tag in item.get("topicTags") or []:
            if not isinstance(tag, dict):
                continue

            tag_name = tag.get("name")

            if not isinstance(tag_name, str):
                continue

            topic_name = LEETCODE_TOPIC_TAG_MAPPING.get(
                tag_name.strip().lower()
            )

            if topic_name:
                topic = topics_by_name.get(
                    topic_name.lower()
                )

                if topic:
                    matched_topics[topic.id] = topic

        # Prepare the shared catalogue problem.
        problem = CodingProblem(
            platform="leetcode",
            external_problem_id=external_id,
            title=str(title).strip()[:255],
            problem_url=(
                f"https://leetcode.com/problems/{slug}/"
            ),
            difficulty=difficulty,
        )

        # Associate the problem with its matching topics.
        for topic in matched_topics.values():
            problem.problem_topics.append(
                ProblemTopic(topic_id=topic.id)
            )
            topic_associations += 1

        # Save only when dry_run is explicitly disabled.
        if not dry_run:
            db.add(problem)

        created += 1

    # Commit all imported problems together.
    if not dry_run:
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise

    return {
        "platform": "leetcode",
        "total_fetched": len(problems),
        "new_problems": created,
        "skipped_existing": skipped_existing,
        "skipped_premium": skipped_premium,
        "skipped_invalid": skipped_invalid,
        "topic_associations": topic_associations,
        "dry_run": dry_run,
    }
