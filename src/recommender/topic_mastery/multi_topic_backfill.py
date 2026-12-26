
"""
Conservative multi-topic association backfill.

Default behavior:
    - Fetch platform metadata.
    - Identify missing topic associations.
    - Save proposed additions to a JSON file.
    - Do not modify the database.

Applying changes requires:
    - A previously generated proposal JSON file.
    - Manual review of each proposed association.
    - approved=true on the proposals to apply.
    - The explicit --apply flag.

Existing associations are never deleted.
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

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
    LEETCODE_TOPIC_TAG_MAPPING,
    TOPIC_TAG_MAPPING,
    _normalize_tag,
)


DEFAULT_PROPOSAL_FILE = Path(
    "multi_topic_backfill_proposals.json"
)

EXCLUDED_TOPIC_NAMES = {
    "Admin Permission Test",
}

# These generic tags are not sufficient evidence for
# assigning a problem to Graph or Recursion.
AMBIGUOUS_TAGS = {
    "dfs and similar",
    "dfs",
    "depth first search",
    "depth-first search",
    "bfs",
    "breadth first search",
    "breadth-first search",
    "backtracking",
    "sorting",
    "implementation",
    "brute force",
    "constructive algorithms",
    "two pointers",
    "binary search",
}

SUPPORTED_PLATFORMS = {
    "leetcode",
    "codeforces",
}


def _normalize_tags(raw_tags) -> list[str]:
    """Normalize metadata tags without changing their meaning."""

    normalized = []

    if not raw_tags:
        return normalized

    for tag in raw_tags:
        if isinstance(tag, dict):
            tag = tag.get("name")

        if not isinstance(tag, str):
            continue

        value = _normalize_tag(tag)

        if value and value not in normalized:
            normalized.append(value)

    return normalized


def _get_topic_mapping(platform: str) -> dict:
    """Return the existing platform-specific mapping."""

    if platform == "leetcode":
        return LEETCODE_TOPIC_TAG_MAPPING

    if platform == "codeforces":
        return TOPIC_TAG_MAPPING

    raise ValueError(
        f"Unsupported platform: {platform}"
    )


def _get_metadata_tags(
    platform: str,
    metadata: dict,
) -> list[str]:
    """Extract topic tags from platform metadata."""

    if platform == "leetcode":
        return _normalize_tags(
            metadata.get("topicTags", [])
        )

    if platform == "codeforces":
        return _normalize_tags(
            metadata.get("tags", [])
        )

    return []


def _get_external_problem_id(
    platform: str,
    metadata: dict,
) -> str | None:
    """Build the same external IDs used by ingestion."""

    if platform == "leetcode":
        value = metadata.get("frontendQuestionId")

        if value is None:
            return None

        return str(value)

    if platform == "codeforces":
        contest_id = metadata.get("contestId")
        index = metadata.get("index")

        if contest_id is None or not index:
            return None

        return f"{contest_id}-{index}"

    return None


def _get_proposed_topic_names(
    platform: str,
    metadata: dict,
) -> list[str]:
    """
    Map clear metadata tags to existing topic names.

    Ambiguous tags are excluded before mapping.
    Only topics already represented in the ingestion
    mapping can be proposed.
    """

    mapping = _get_topic_mapping(platform)

    tags = _get_metadata_tags(
        platform,
        metadata,
    )

    proposed_names = []

    for tag in tags:
        if tag in AMBIGUOUS_TAGS:
            continue

        topic_name = mapping.get(tag)

        if not isinstance(topic_name, str):
            continue

        topic_name = topic_name.strip()

        if not topic_name:
            continue

        if topic_name in EXCLUDED_TOPIC_NAMES:
            continue

        if topic_name not in proposed_names:
            proposed_names.append(topic_name)

    return sorted(proposed_names)


def _unwrap_metadata(
    platform: str,
    result,
) -> list[dict]:
    """Normalize common metadata response shapes."""

    if result is None:
        return []

    if isinstance(result, list):
        return [
            item
            for item in result
            if isinstance(item, dict)
        ]

    if isinstance(result, dict):
        possible_keys = (
            ["data", "problems", "stat_status_pairs"]
            if platform == "codeforces"
            else ["data", "questions", "problems"]
        )

        for key in possible_keys:
            value = result.get(key)

            if isinstance(value, list):
                return [
                    item
                    for item in value
                    if isinstance(item, dict)
                ]

            if isinstance(value, dict):
                nested = value.get("problem")

                if isinstance(nested, list):
                    return [
                        item
                        for item in nested
                        if isinstance(item, dict)
                    ]

        # LeetCode GraphQL-style responses may wrap
        # question data in data.problemsetQuestionList.
        data = result.get("data")

        if isinstance(data, dict):
            question_list = data.get(
                "problemsetQuestionList"
            )

            if isinstance(question_list, dict):
                questions = question_list.get("questions")

                if isinstance(questions, list):
                    return [
                        item
                        for item in questions
                        if isinstance(item, dict)
                    ]

        raise ValueError(
            f"Could not identify the {platform} metadata list."
        )

    raise ValueError(
        f"Unexpected {platform} metadata response type: "
        f"{type(result).__name__}"
    )


def _fetch_platform_metadata(
    platform: str,
) -> list[dict]:
    """Fetch platform metadata using existing clients."""

    if platform == "leetcode":
        result = fetch_leetcode_problems()

    elif platform == "codeforces":
        result = fetch_codeforces_problems()

    else:
        raise ValueError(
            f"Unsupported platform: {platform}"
        )

    return _unwrap_metadata(
        platform,
        result,
    )


def _load_database_data(db):
    """Load existing problems, topics, and associations."""

    problems = db.scalars(
        select(CodingProblem)
    ).all()

    topics = db.scalars(
        select(Topic)
    ).all()

    associations = db.execute(
        select(
            ProblemTopic.problem_id,
            ProblemTopic.topic_id,
        )
    ).all()

    problems_by_platform_and_external_id = {
        (
            problem.platform,
            str(problem.external_problem_id),
        ): problem
        for problem in problems
    }

    topics_by_name = {
        topic.name: topic
        for topic in topics
    }

    existing_associations = {
        (
            association.problem_id,
            association.topic_id,
        )
        for association in associations
    }

    topic_ids_by_problem = {}

    for problem_id, topic_id in associations:
        topic_ids_by_problem.setdefault(
            problem_id,
            set(),
        ).add(topic_id)

    return (
        problems_by_platform_and_external_id,
        topics_by_name,
        existing_associations,
        topic_ids_by_problem,
    )


def build_backfill_plan(
    db,
    platforms: list[str] | None = None,
) -> dict:
    """
    Build proposed additions without modifying the database.
    """

    platforms = platforms or [
        "leetcode",
        "codeforces",
    ]

    invalid_platforms = (
        set(platforms) - SUPPORTED_PLATFORMS
    )

    if invalid_platforms:
        raise ValueError(
            f"Unsupported platforms: {sorted(invalid_platforms)}"
        )

    (
        problems_by_key,
        topics_by_name,
        existing_associations,
        topic_ids_by_problem,
    ) = _load_database_data(db)

    proposals = []

    summary = {
        "platforms": {},
        "total_metadata_records": 0,
        "matched_database_problems": 0,
        "unmatched_metadata_records": 0,
        "proposed_associations": 0,
        "already_existing_associations": 0,
        "missing_topics": [],
        "ambiguous_tags_excluded": len(AMBIGUOUS_TAGS),
    }

    for platform in platforms:
        metadata_records = _fetch_platform_metadata(
            platform
        )

        platform_summary = {
            "metadata_records": len(metadata_records),
            "matched_problems": 0,
            "unmatched_metadata": 0,
            "proposed_associations": 0,
            "already_existing_associations": 0,
        }

        for metadata in metadata_records:
            external_id = _get_external_problem_id(
                platform,
                metadata,
            )

            if external_id is None:
                platform_summary[
                    "unmatched_metadata"
                ] += 1
                continue

            problem = problems_by_key.get(
                (
                    platform,
                    external_id,
                )
            )

            if problem is None:
                platform_summary[
                    "unmatched_metadata"
                ] += 1
                continue

            platform_summary["matched_problems"] += 1

            proposed_topic_names = _get_proposed_topic_names(
                platform,
                metadata,
            )

            for topic_name in proposed_topic_names:
                topic = topics_by_name.get(
                    topic_name
                )

                if topic is None:
                    if topic_name not in summary["missing_topics"]:
                        summary["missing_topics"].append(
                            topic_name
                        )
                    continue

                association_key = (
                    problem.id,
                    topic.id,
                )

                if association_key in existing_associations:
                    platform_summary[
                        "already_existing_associations"
                    ] += 1
                    continue

                # Do not propose duplicate entries within
                # the same plan.
                if any(
                    item["problem_id"] == str(problem.id)
                    and item["topic_id"] == str(topic.id)
                    for item in proposals
                ):
                    continue

                current_topic_names = sorted(
                    topic.name
                    for topic_id in topic_ids_by_problem.get(
                        problem.id,
                        set(),
                    )
                    if topic_id in {
                        item.id
                        for item in topics_by_name.values()
                    }
                )

                proposals.append({
                    "proposal_id": (
                        f"{platform}:{external_id}:{topic.name}"
                    ),
                    "platform": platform,
                    "external_problem_id": external_id,
                    "problem_id": str(problem.id),
                    "problem_title": problem.title,
                    "topic_id": str(topic.id),
                    "proposed_topic": topic.name,
                    "existing_topics": current_topic_names,
                    "evidence_tags": _get_metadata_tags(
                        platform,
                        metadata,
                    ),
                    "approved": False,
                })

                platform_summary[
                    "proposed_associations"
                ] += 1

        summary["platforms"][platform] = platform_summary

        summary["total_metadata_records"] += (
            platform_summary["metadata_records"]
        )

        summary["matched_database_problems"] += (
            platform_summary["matched_problems"]
        )

        summary["unmatched_metadata_records"] += (
            platform_summary["unmatched_metadata"]
        )

        summary["proposed_associations"] += (
            platform_summary["proposed_associations"]
        )

        summary["already_existing_associations"] += (
            platform_summary["already_existing_associations"]
        )

    proposals.sort(
        key=lambda item: (
            item["platform"],
            item["problem_title"].casefold(),
            item["proposed_topic"],
        )
    )

    return {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "mode": "review_required",
        "summary": summary,
        "proposals": proposals,
    }


def save_plan(
    plan: dict,
    output_file: Path,
) -> None:
    """Write a proposal plan to JSON."""

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output_file.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            plan,
            file,
            indent=2,
            ensure_ascii=False,
        )


def load_approved_proposals(
    approval_file: Path,
) -> list[dict]:
    """Load only individually approved proposals."""

    with approval_file.open(
        "r",
        encoding="utf-8",
    ) as file:
        plan = json.load(file)

    if not isinstance(plan, dict):
        raise ValueError(
            "Approval file must contain a JSON object."
        )

    if plan.get("mode") != "review_required":
        raise ValueError(
            "Unexpected proposal file format."
        )

    proposals = plan.get("proposals")

    if not isinstance(proposals, list):
        raise ValueError(
            "Proposal file does not contain a valid proposals list."
        )

    approved = [
        proposal
        for proposal in proposals
        if isinstance(proposal, dict)
        and proposal.get("approved") is True
    ]

    if not approved:
        raise ValueError(
            "No proposals have been manually approved."
        )

    return approved


def apply_approved_proposals(
    db,
    approval_file: Path,
) -> dict:
    """
    Apply manually approved additions.

    Existing associations are preserved.
    Every proposed problem/topic pair is revalidated
    against the current database before insertion.
    """

    approved = load_approved_proposals(
        approval_file
    )

    applied = 0
    skipped_existing = 0
    skipped_invalid = 0

    try:
        for proposal in approved:
            problem_id = proposal.get("problem_id")
            topic_id = proposal.get("topic_id")

            if not problem_id or not topic_id:
                skipped_invalid += 1
                continue

            problem = db.get(
                CodingProblem,
                problem_id,
            )

            topic = db.get(
                Topic,
                topic_id,
            )

            if problem is None or topic is None:
                skipped_invalid += 1
                continue

            if topic.name in EXCLUDED_TOPIC_NAMES:
                skipped_invalid += 1
                continue

            if (
                problem.platform != proposal.get("platform")
                or str(problem.external_problem_id)
                != str(proposal.get("external_problem_id"))
                or topic.name != proposal.get("proposed_topic")
            ):
                skipped_invalid += 1
                continue

            existing = db.scalar(
                select(ProblemTopic).where(
                    ProblemTopic.problem_id == problem.id,
                    ProblemTopic.topic_id == topic.id,
                )
            )

            if existing is not None:
                skipped_existing += 1
                continue

            db.add(
                ProblemTopic(
                    problem_id=problem.id,
                    topic_id=topic.id,
                )
            )

            try:
                db.flush()
            except IntegrityError:
                db.rollback()
                skipped_existing += 1
                continue

            applied += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "approved_proposals": len(approved),
        "applied_associations": applied,
        "skipped_existing": skipped_existing,
        "skipped_invalid": skipped_invalid,
    }


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Conservative multi-topic association backfill."
        )
    )

    parser.add_argument(
        "--platform",
        choices=["leetcode", "codeforces", "all"],
        default="all",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_PROPOSAL_FILE,
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help=(
            "Apply individually approved proposals "
            "from --approval-file."
        ),
    )

    parser.add_argument(
        "--approval-file",
        type=Path,
        help="Previously generated and manually reviewed JSON file.",
    )

    args = parser.parse_args()

    db = SessionLocal()

    try:
        if args.apply:
            if args.approval_file is None:
                parser.error(
                    "--apply requires --approval-file."
                )

            result = apply_approved_proposals(
                db,
                args.approval_file,
            )

            print(
                json.dumps(
                    result,
                    indent=2,
                )
            )

            return

        platforms = (
            ["leetcode", "codeforces"]
            if args.platform == "all"
            else [args.platform]
        )

        plan = build_backfill_plan(
            db,
            platforms=platforms,
        )

        save_plan(
            plan,
            args.output,
        )

        print(
            json.dumps(
                plan["summary"],
                indent=2,
            )
        )

        print(
            f"\nProposal file saved to: {args.output}"
        )

        print(
            "\nNo database changes were made."
        )

        print(
            "Review the JSON file and set approved=true "
            "only for associations you want to add."
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()
