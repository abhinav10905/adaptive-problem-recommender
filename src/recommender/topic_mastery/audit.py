
import json
from collections import Counter, defaultdict

from sqlalchemy import select, text

from recommender.database.connection import SessionLocal
from recommender.database.models import (
    CodingProblem,
    ProblemTopic,
    Topic,
)
from recommender.integrations.codeforces.client import (
    fetch_problems as fetch_codeforces_problems,
)
from recommender.integrations.leetcode.client import (
    fetch_problems as fetch_leetcode_problems,
)
from recommender.topic_mastery.ingestion import (
    _leetcode_topic_matcher,
    _codeforces_topic_matcher,
    _parse_leetcode_problem,
    _parse_codeforces_problem,
)


MAX_EXAMPLES = 100

TREE_TAGS = {
    "tree",
    "trees",
    "binary tree",
    "binary search tree",
}

EXPLICIT_GRAPH_TAGS = {
    "graph",
    "graphs",
    "graph theory",
    "union find",
    "union-find",
    "shortest path",
    "shortest paths",
    "topological sort",
    "minimum spanning tree",
    "strongly connected component",
    "eulerian circuit",
    "dsu",
    "graph matchings",
    "flows",
    "flow",
    "2-sat",
    "dijkstra's algorithm",
    "bipartite graph",
}

RECURSION_TAGS = {
    "recursion",
    "backtracking",
}


def normalize_tag(tag):
    """Normalize a tag without changing its meaning."""

    if not isinstance(tag, str):
        return None

    normalized = " ".join(tag.strip().lower().split())

    return normalized or None


def normalize_tags(platform, item):
    """Extract original platform tags without changing their meaning."""

    if platform == "leetcode":
        raw_tags = item.get("topicTags") or []

        tags = [
            tag.get("name", "")
            for tag in raw_tags
            if isinstance(tag, dict)
        ]
    else:
        tags = item.get("tags") or []

    return sorted({
        normalized
        for tag in tags
        if (normalized := normalize_tag(tag))
    })


def classify_association(
    platform,
    topic_name,
    tags,
    expected_topic_names,
):
    """
    Classify an existing association for investigation.

    Categories are review indicators only.
    No category authorizes automatic deletion.
    """

    normalized_topic = (
        topic_name.strip().lower()
        if isinstance(topic_name, str)
        else ""
    )

    normalized_tags = {
        normalized
        for tag in tags
        if (normalized := normalize_tag(tag))
    }

    expected = {
        name.strip().lower()
        for name in expected_topic_names
        if isinstance(name, str)
    }

    if normalized_topic in expected:
        return "supported"

    if (
        normalized_topic == "recursion"
        and platform == "leetcode"
        and normalized_tags.intersection(RECURSION_TAGS)
    ):
        return "potentially_valid_recursion"

    if (
        normalized_topic == "recursion"
        and platform == "codeforces"
        and "dfs and similar" in normalized_tags
    ):
        return "recursion_requires_manual_review"

    has_tree_tag = bool(
        normalized_tags.intersection(TREE_TAGS)
    )

    has_explicit_graph_tag = bool(
        normalized_tags.intersection(EXPLICIT_GRAPH_TAGS)
    )

    if (
        normalized_topic == "graph"
        and has_tree_tag
        and not has_explicit_graph_tag
    ):
        return "graph_vs_trees_review"

    return "manual_review"


def audit_platform(
    db,
    platform,
    fetched_items,
    parser,
    matcher,
    topics_by_name,
):
    """Audit one platform without changing database records."""

    existing_rows = db.execute(
        select(
            CodingProblem.id,
            CodingProblem.external_problem_id,
            CodingProblem.title,
            ProblemTopic.topic_id,
            Topic.name,
        )
        .outerjoin(
            ProblemTopic,
            ProblemTopic.problem_id == CodingProblem.id,
        )
        .outerjoin(
            Topic,
            Topic.id == ProblemTopic.topic_id,
        )
        .where(
            CodingProblem.platform == platform
        )
    ).all()

    existing_problems = {}

    for row in existing_rows:
        problem_id = row.id

        if problem_id not in existing_problems:
            existing_problems[problem_id] = {
                "external_id": str(row.external_problem_id),
                "title": row.title,
                "existing_topics": {},
            }

        if row.topic_id is not None:
            existing_problems[problem_id]["existing_topics"][
                row.topic_id
            ] = row.name

    # Build a metadata lookup.
    # Keep the first valid occurrence of each external ID.
    fetched_by_external_id = {}

    duplicate_metadata_count = 0
    invalid_metadata_count = 0
    skipped_special_count = 0

    for item in fetched_items:
        parsed = parser(item)

        if parsed is None:
            invalid_metadata_count += 1
            continue

        if parsed.get("skip_reason"):
            skipped_special_count += 1
            continue

        external_id = str(parsed["external_id"])

        if external_id in fetched_by_external_id:
            duplicate_metadata_count += 1
            continue

        fetched_by_external_id[external_id] = {
            "item": item,
            "title": parsed["title"],
            "tags": normalize_tags(platform, item),
        }

    category_counts = Counter()
    topic_category_counts = defaultdict(Counter)
    tag_category_counts = defaultdict(Counter)

    examples = defaultdict(list)

    missing = []
    metadata_not_found = []

    for problem in existing_problems.values():
        external_id = problem["external_id"]

        metadata = fetched_by_external_id.get(external_id)

        if metadata is None:
            metadata_not_found.append({
                "external_id": external_id,
                "title": problem["title"],
                "existing_topics": sorted(
                    problem["existing_topics"].values()
                ),
            })
            continue

        tags = set(metadata["tags"])

        expected_topics = matcher(
            metadata["item"],
            topics_by_name,
        )

        expected_topic_names = {
            topic.name
            for topic in expected_topics.values()
        }

        expected_topic_ids = set(expected_topics.keys())

        existing_topic_ids = set(
            problem["existing_topics"].keys()
        )

        missing_ids = (
            expected_topic_ids - existing_topic_ids
        )

        if missing_ids:
            missing.append({
                "external_id": external_id,
                "title": problem["title"],
                "missing_topics": sorted(
                    expected_topics[topic_id].name
                    for topic_id in missing_ids
                ),
                "existing_topics": sorted(
                    problem["existing_topics"].values()
                ),
                "source_tags": metadata["tags"],
            })

        for topic_id, topic_name in problem[
            "existing_topics"
        ].items():

            category = classify_association(
                platform=platform,
                topic_name=topic_name,
                tags=tags,
                expected_topic_names=expected_topic_names,
            )

            category_counts[category] += 1

            topic_category_counts[topic_name][category] += 1

            if category != "supported":

                for tag in metadata["tags"]:
                    tag_category_counts[tag][category] += 1

                if len(examples[category]) < MAX_EXAMPLES:
                    examples[category].append({
                        "external_id": external_id,
                        "title": problem["title"],
                        "existing_topic": topic_name,
                        "source_tags": metadata["tags"],
                        "recognized_topics": sorted(
                            expected_topic_names
                        ),
                    })

    return {
        "platform": platform,
        "database_problem_count": len(existing_problems),
        "fetched_metadata_count": len(fetched_by_external_id),
        "matched_metadata_count": (
            len(existing_problems) - len(metadata_not_found)
        ),
        "duplicate_metadata_count": duplicate_metadata_count,
        "invalid_metadata_count": invalid_metadata_count,
        "skipped_special_count": skipped_special_count,
        "association_category_counts": dict(category_counts),
        "association_categories_by_topic": {
            topic: dict(counts)
            for topic, counts in sorted(
                topic_category_counts.items()
            )
        },
        "frequent_tags_in_reviewed_associations": [
            {
                "tag": tag,
                "category_counts": dict(counts),
                "total": sum(counts.values()),
            }
            for tag, counts in sorted(
                tag_category_counts.items(),
                key=lambda item: (
                    sum(item[1].values()),
                    item[0],
                ),
                reverse=True,
            )[:50]
        ],
        "review_examples": dict(examples),
        "missing_association_count": len(missing),
        "missing_associations": missing[:MAX_EXAMPLES],
        "metadata_not_found_count": len(metadata_not_found),
        "metadata_not_found": metadata_not_found[:MAX_EXAMPLES],
        "examples_truncated": {
            category: len(items) > MAX_EXAMPLES
            for category, items in examples.items()
        },
        "missing_associations_truncated": (
            len(missing) > MAX_EXAMPLES
        ),
        "metadata_not_found_truncated": (
            len(metadata_not_found) > MAX_EXAMPLES
        ),
    }


def run_audit():
    """Run a read-only audit across LeetCode and Codeforces."""

    db = SessionLocal()

    try:
        # Must be the first database statement in this transaction.
        db.execute(
            text("SET TRANSACTION READ ONLY")
        )

        topics = db.scalars(
            select(Topic)
        ).all()

        topics_by_name = {
            topic.name.strip().lower(): topic
            for topic in topics
            if topic.name
        }

        leetcode_items = fetch_leetcode_problems()
        codeforces_items = fetch_codeforces_problems()

        leetcode_report = audit_platform(
            db=db,
            platform="leetcode",
            fetched_items=leetcode_items,
            parser=_parse_leetcode_problem,
            matcher=_leetcode_topic_matcher,
            topics_by_name=topics_by_name,
        )

        codeforces_report = audit_platform(
            db=db,
            platform="codeforces",
            fetched_items=codeforces_items,
            parser=_parse_codeforces_problem,
            matcher=_codeforces_topic_matcher,
            topics_by_name=topics_by_name,
        )

        report = {
            "audit_type": "read_only",
            "database_modified": False,
            "classification_basis": (
                "Original platform tags, conservative topic mappings, "
                "and explicit manual-review categories."
            ),
            "automatic_deletion_performed": False,
            "automatic_association_insertion_performed": False,
            "results": [
                leetcode_report,
                codeforces_report,
            ],
        }

        print(
            json.dumps(
                report,
                indent=2,
                default=str,
            )
        )

    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    run_audit()
