
from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import (
    CodingProblem,
    ProblemTopic,
    Topic,
)
from recommender.integrations.codeforces.client import fetch_problems
from recommender.integrations.leetcode.client import (
    fetch_problems as fetch_leetcode_problems,
)


TOPIC_DESCRIPTIONS = {
    "Arrays": "Array manipulation, indexing, and traversal.",
    "Strings": "String processing, matching, and manipulation.",
    "Trees": "Tree data structures and tree algorithms.",
    "Dynamic Programming": "Optimization using dynamic programming.",
    "Linked Lists": "Linked list data structures and operations.",
    "Binary Search": "Binary search and search-space reduction.",
    "Recursion": "Recursive problem-solving techniques.",
    "Stack and Queue": "Stack and queue data structures and algorithms.",
    "Graph": "Graph traversal and graph algorithms.",
}


# Conservative Codeforces classification.
# Ambiguous tags are intentionally excluded.
TOPIC_TAG_MAPPING = {
    "arrays": ("Arrays",),
    "array": ("Arrays",),
    "strings": ("Strings",),
    "string": ("Strings",),

    "trees": ("Trees",),
    "tree": ("Trees",),

    "dp": ("Dynamic Programming",),
    "dynamic programming": ("Dynamic Programming",),

    "linked list": ("Linked Lists",),
    "linked lists": ("Linked Lists",),

    "binary search": ("Binary Search",),

    "graphs": ("Graph",),
    "graph": ("Graph",),
    "shortest paths": ("Graph",),
    "shortest path": ("Graph",),
    "dsu": ("Graph",),
    "disjoint set union": ("Graph",),
    "graph matchings": ("Graph",),
    "flows": ("Graph",),
    "flow": ("Graph",),
    "2-sat": ("Graph",),

    "expression parsing": ("Stack and Queue",),
}


# Conservative LeetCode classification.
LEETCODE_TOPIC_TAG_MAPPING = {
    # Arrays
    "array": ("Arrays",),
    "prefix sum": ("Arrays",),
    "two pointers": ("Arrays",),
    "sliding window": ("Arrays",),

    # Strings
    "string": ("Strings",),
    "string matching": ("Strings",),

    # Trees
    "tree": ("Trees",),
    "trees": ("Trees",),
    "binary tree": ("Trees",),
    "binary search tree": ("Trees",),

    # Dynamic Programming
    "dynamic programming": ("Dynamic Programming",),

    # Linked Lists
    "linked list": ("Linked Lists",),

    # Binary Search
    "binary search": ("Binary Search",),

    # Recursion
    "recursion": ("Recursion",),

    # Stack and Queue
    "stack": ("Stack and Queue",),
    "queue": ("Stack and Queue",),
    "monotonic stack": ("Stack and Queue",),
    "monotonic queue": ("Stack and Queue",),

    # Graph
    "graph": ("Graph",),
    "graphs": ("Graph",),
    "graph theory": ("Graph",),
    "union find": ("Graph",),
    "union-find": ("Graph",),
    "shortest path": ("Graph",),
    "dijkstra's algorithm": ("Graph",),
    "topological sort": ("Graph",),
    "minimum spanning tree": ("Graph",),
    "strongly connected component": ("Graph",),
    "eulerian circuit": ("Graph",),
    "bipartite graph": ("Graph",),
}


BATCH_SIZE = 500


def initialize_topics(db: Session) -> dict:
    """Create missing shared topics without external API calls."""

    existing_names = {
        name.strip().lower()
        for name in db.scalars(select(Topic.name)).all()
        if name
    }

    created = []
    already_existing = []
    new_topics = []

    try:
        for name, description in TOPIC_DESCRIPTIONS.items():
            if name.lower() in existing_names:
                already_existing.append(name)
                continue

            new_topics.append(
                Topic(
                    name=name,
                    description=description,
                )
            )
            created.append(name)

        db.add_all(new_topics)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "total_topics": len(TOPIC_DESCRIPTIONS),
        "created_topics": created,
        "already_existing_topics": already_existing,
        "created_count": len(created),
        "already_existing_count": len(already_existing),
    }


def get_difficulty(rating: int) -> str:
    if rating <= 1200:
        return "Easy"

    if rating <= 1800:
        return "Medium"

    return "Hard"


def _normalize_tag(tag) -> str | None:
    if not isinstance(tag, str):
        return None

    normalized = " ".join(tag.strip().lower().split())

    return normalized or None


def _get_topics_by_name(db: Session) -> dict:
    topics = db.scalars(select(Topic)).all()

    return {
        topic.name.strip().lower(): topic
        for topic in topics
        if topic.name
    }


def _get_matched_topics(
    tags: list,
    mapping: dict,
    topics_by_name: dict,
    tag_extractor=None,
) -> dict:
    """
    Return every topic supported by the supplied tags.

    A problem can be associated with multiple topics.
    Existing associations are handled separately during syncing.
    """

    matched_topics = {}
    normalized_tags = set()

    for tag in tags or []:
        if tag_extractor:
            tag = tag_extractor(tag)

        normalized_tag = _normalize_tag(tag)

        if normalized_tag:
            normalized_tags.add(normalized_tag)

    for normalized_tag in normalized_tags:
        topic_names = mapping.get(normalized_tag, ())

        for topic_name in topic_names:
            topic = topics_by_name.get(topic_name.lower())

            if topic:
                matched_topics[topic.id] = topic

    return matched_topics


def _get_codeforces_topics(
    tags: list,
    topics_by_name: dict,
) -> dict:
    """
    Match explicit Codeforces tags only.

    'dfs and similar' is deliberately excluded because it
    does not reliably distinguish Graph, Trees, and Recursion.
    """

    return _get_matched_topics(
        tags=tags,
        mapping=TOPIC_TAG_MAPPING,
        topics_by_name=topics_by_name,
    )


def _load_existing_data(
    db: Session,
    platform: str,
) -> tuple[dict, dict]:
    """Load existing problems and their topic associations."""

    existing_rows = db.execute(
        select(
            CodingProblem.external_problem_id,
            CodingProblem.id,
        ).where(
            CodingProblem.platform == platform
        )
    ).all()

    existing_by_external_id = {
        str(external_id): problem_id
        for external_id, problem_id in existing_rows
    }

    association_rows = db.execute(
        select(
            CodingProblem.external_problem_id,
            ProblemTopic.topic_id,
        )
        .join(
            ProblemTopic,
            ProblemTopic.problem_id == CodingProblem.id,
        )
        .where(
            CodingProblem.platform == platform
        )
    ).all()

    existing_topic_ids = {}

    for external_id, topic_id in association_rows:
        key = str(external_id)

        existing_topic_ids.setdefault(
            key,
            set(),
        ).add(topic_id)

    return existing_by_external_id, existing_topic_ids


def _save_in_batches(
    db: Session,
    objects: list,
) -> None:
    """Add objects in manageable batches."""

    for start in range(0, len(objects), BATCH_SIZE):
        db.add_all(
            objects[start:start + BATCH_SIZE]
        )


def _sync_problems(
    db: Session,
    platform: str,
    items: list,
    dry_run: bool,
    item_parser,
    topic_matcher,
    skipped_counter_name: str,
) -> dict:
    """
    Import new problems and add missing topic associations.

    Existing topic associations are never deleted.

    dry_run=True:
        Does not commit any changes.

    dry_run=False:
        Creates problems and missing associations.
    """

    topics_by_name = _get_topics_by_name(db)

    existing_by_id, existing_topic_ids = _load_existing_data(
        db,
        platform,
    )

    seen_ids = set()

    new_problems = []
    new_associations = []
    existing_associations = []

    created = 0
    updated_existing = 0
    skipped_existing = 0
    skipped_invalid = 0
    skipped_special = 0
    topic_association_count = 0

    try:
        for item in items:
            parsed = item_parser(item)

            if parsed is None:
                skipped_invalid += 1
                continue

            external_id = parsed["external_id"]

            if external_id in seen_ids:
                skipped_existing += 1
                continue

            seen_ids.add(external_id)

            if parsed.get("skip_reason"):
                if parsed["skip_reason"] == "special":
                    skipped_special += 1
                else:
                    skipped_invalid += 1

                continue

            matched_topics = topic_matcher(
                item,
                topics_by_name,
            )

            matched_topic_ids = set(matched_topics.keys())

            if external_id in existing_by_id:
                skipped_existing += 1

                current_topic_ids = existing_topic_ids.get(
                    external_id,
                    set(),
                )

                missing_topic_ids = (
                    matched_topic_ids - current_topic_ids
                )

                if missing_topic_ids:
                    updated_existing += 1

                    topic_association_count += len(
                        missing_topic_ids
                    )

                    if not dry_run:
                        problem_id = existing_by_id[external_id]

                        for topic_id in missing_topic_ids:
                            existing_associations.append(
                                ProblemTopic(
                                    problem_id=problem_id,
                                    topic_id=topic_id,
                                )
                            )

                continue

            problem = CodingProblem(
                platform=platform,
                external_problem_id=external_id,
                title=parsed["title"],
                problem_url=parsed["problem_url"],
                difficulty=parsed["difficulty"],
            )

            new_problems.append(problem)

            new_associations.extend(
                (problem, topic_id)
                for topic_id in matched_topic_ids
            )

            created += 1

            topic_association_count += len(
                matched_topic_ids
            )

        if not dry_run:
            _save_in_batches(
                db,
                new_problems,
            )

            db.flush()

            new_topic_associations = [
                ProblemTopic(
                    problem_id=problem.id,
                    topic_id=topic_id,
                )
                for problem, topic_id in new_associations
            ]

            _save_in_batches(
                db,
                existing_associations + new_topic_associations,
            )

            db.commit()

    except Exception:
        db.rollback()
        raise

    result = {
        "platform": platform,
        "total_fetched": len(items),
        "new_problems": created,
        "updated_existing_problems": updated_existing,
        "skipped_existing": skipped_existing,
        "skipped_invalid": skipped_invalid,
        "new_topic_associations": topic_association_count,
        "dry_run": dry_run,
    }

    result[skipped_counter_name] = skipped_special

    return result


def _parse_leetcode_problem(item: dict) -> dict | None:
    external_id = item.get("frontendQuestionId")
    title = item.get("title")
    slug = item.get("titleSlug")
    difficulty = item.get("difficulty")

    if not external_id:
        return None

    external_id = str(external_id).strip()

    if (
        not external_id
        or not title
        or not str(title).strip()
        or not slug
    ):
        return None

    if difficulty not in ("Easy", "Medium", "Hard"):
        return None

    if item.get("paidOnly") is True:
        return {
            "external_id": external_id,
            "skip_reason": "special",
        }

    return {
        "external_id": external_id,
        "title": str(title).strip()[:255],
        "problem_url": (
            f"https://leetcode.com/problems/{slug}/"
        ),
        "difficulty": difficulty,
    }


def _leetcode_topic_matcher(
    item: dict,
    topics_by_name: dict,
) -> dict:
    return _get_matched_topics(
        tags=item.get("topicTags") or [],
        mapping=LEETCODE_TOPIC_TAG_MAPPING,
        topics_by_name=topics_by_name,
        tag_extractor=lambda tag: (
            tag.get("name")
            if isinstance(tag, dict)
            else None
        ),
    )


def _parse_codeforces_problem(item: dict) -> dict | None:
    contest_id = item.get("contestId")
    problem_index = item.get("index")
    title = item.get("name")
    rating = item.get("rating")

    if (
        contest_id is None
        or not problem_index
        or not title
        or not str(title).strip()
    ):
        return None

    external_id = f"{contest_id}-{problem_index}"

    if rating is None:
        return {
            "external_id": external_id,
            "skip_reason": "special",
        }

    try:
        rating = int(rating)
    except (TypeError, ValueError):
        return {
            "external_id": external_id,
            "skip_reason": "special",
        }

    if rating <= 0:
        return {
            "external_id": external_id,
            "skip_reason": "special",
        }

    return {
        "external_id": external_id,
        "title": str(title).strip()[:255],
        "problem_url": (
            "https://codeforces.com/problemset/problem/"
            f"{contest_id}/{problem_index}"
        ),
        "difficulty": get_difficulty(rating),
    }


def _codeforces_topic_matcher(
    item: dict,
    topics_by_name: dict,
) -> dict:
    return _get_codeforces_topics(
        tags=item.get("tags") or [],
        topics_by_name=topics_by_name,
    )


def sync_leetcode_problems(
    db: Session,
    dry_run: bool = True,
) -> dict:
    """Import free LeetCode problems and missing topic associations."""

    problems = fetch_leetcode_problems()

    return _sync_problems(
        db=db,
        platform="leetcode",
        items=problems,
        dry_run=dry_run,
        item_parser=_parse_leetcode_problem,
        topic_matcher=_leetcode_topic_matcher,
        skipped_counter_name="skipped_premium",
    )


def sync_codeforces_problems(
    db: Session,
    dry_run: bool = True,
) -> dict:
    """Import rated Codeforces problems and missing topic associations."""

    problems = fetch_problems()

    return _sync_problems(
        db=db,
        platform="codeforces",
        items=problems,
        dry_run=dry_run,
        item_parser=_parse_codeforces_problem,
        topic_matcher=_codeforces_topic_matcher,
        skipped_counter_name="skipped_unrated",
    )
