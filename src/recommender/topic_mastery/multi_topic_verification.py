
"""
Read-only verification of multi-topic associations.

This script does not insert, update, or delete database records.

PostgreSQL transactions are explicitly marked READ ONLY.
"""

import json
from datetime import datetime, timezone

from sqlalchemy import func, select, text

from recommender.database.connection import SessionLocal
from recommender.database.models import (
    CodingProblem,
    ProblemTopic,
    Topic,
)


EXCLUDED_TOPIC_NAMES = {
    "Admin Permission Test",
}


def _count(db, statement) -> int:
    """Return a scalar count, defaulting to zero."""

    return int(
        db.scalar(statement) or 0
    )


def _get_multi_topic_summary(db) -> dict:
    """Count problems associated with more than one topic."""

    topic_counts = (
        select(
            ProblemTopic.problem_id.label("problem_id"),
            func.count(
                ProblemTopic.topic_id
            ).label("topic_count"),
        )
        .group_by(
            ProblemTopic.problem_id
        )
        .subquery()
    )

    total_multi_topic = _count(
        db,
        select(
            func.count()
        )
        .select_from(topic_counts)
        .where(
            topic_counts.c.topic_count > 1
        ),
    )

    platform_rows = db.execute(
        select(
            CodingProblem.platform,
            func.count().label("problem_count"),
        )
        .join(
            topic_counts,
            topic_counts.c.problem_id == CodingProblem.id,
        )
        .where(
            topic_counts.c.topic_count > 1
        )
        .group_by(
            CodingProblem.platform
        )
        .order_by(
            CodingProblem.platform
        )
    ).all()

    by_platform = {
        row.platform: int(row.problem_count)
        for row in platform_rows
    }

    return {
        "total": total_multi_topic,
        "by_platform": by_platform,
    }


def _get_topic_association_counts(db) -> list[dict]:
    """Count associated problems for each topic."""

    rows = db.execute(
        select(
            Topic.name,
            func.count(
                ProblemTopic.problem_id
            ).label("problem_count"),
        )
        .outerjoin(
            ProblemTopic,
            ProblemTopic.topic_id == Topic.id,
        )
        .group_by(
            Topic.id,
            Topic.name,
        )
        .order_by(
            Topic.name
        )
    ).all()

    return [
        {
            "topic": row.name,
            "problem_count": int(row.problem_count),
            "excluded": (
                row.name in EXCLUDED_TOPIC_NAMES
            ),
        }
        for row in rows
    ]


def _get_duplicate_associations(db) -> list[dict]:
    """Find duplicate problem-topic pairs."""

    rows = db.execute(
        select(
            ProblemTopic.problem_id,
            ProblemTopic.topic_id,
            func.count().label("duplicate_count"),
        )
        .group_by(
            ProblemTopic.problem_id,
            ProblemTopic.topic_id,
        )
        .having(
            func.count() > 1
        )
        .order_by(
            ProblemTopic.problem_id
        )
    ).all()

    return [
        {
            "problem_id": str(row.problem_id),
            "topic_id": str(row.topic_id),
            "duplicate_count": int(row.duplicate_count),
        }
        for row in rows
    ]


def _get_unassociated_problem_count(db) -> int:
    """Count problems that have no topic association."""

    associated_problem_ids = (
        select(ProblemTopic.problem_id)
        .distinct()
    )

    return _count(
        db,
        select(
            func.count()
        )
        .select_from(CodingProblem)
        .where(
            CodingProblem.id.not_in(
                associated_problem_ids
            )
        ),
    )


def _get_admin_topic_associations(db) -> dict:
    """Check associations linked to excluded admin topics."""

    rows = db.execute(
        select(
            Topic.name,
            func.count(
                ProblemTopic.problem_id
            ).label("association_count"),
        )
        .join(
            ProblemTopic,
            ProblemTopic.topic_id == Topic.id,
        )
        .where(
            Topic.name.in_(EXCLUDED_TOPIC_NAMES)
        )
        .group_by(
            Topic.name
        )
        .order_by(
            Topic.name
        )
    ).all()

    return {
        row.name: int(row.association_count)
        for row in rows
    }


def _get_platform_problem_counts(db) -> dict:
    """Count catalog problems by platform."""

    rows = db.execute(
        select(
            CodingProblem.platform,
            func.count(
                CodingProblem.id
            ).label("problem_count"),
        )
        .group_by(
            CodingProblem.platform
        )
        .order_by(
            CodingProblem.platform
        )
    ).all()

    return {
        row.platform: int(row.problem_count)
        for row in rows
    }


def _get_association_count(db) -> int:
    """Count all problem-topic associations."""

    return _count(
        db,
        select(
            func.count()
        ).select_from(ProblemTopic),
    )


def _get_problem_count(db) -> int:
    """Count all catalog problems."""

    return _count(
        db,
        select(
            func.count()
        ).select_from(CodingProblem),
    )


def run_verification(db) -> dict:
    """Run all database verification checks."""

    total_problems = _get_problem_count(db)

    total_associations = _get_association_count(db)

    multi_topic = _get_multi_topic_summary(db)

    topic_counts = _get_topic_association_counts(db)

    duplicates = _get_duplicate_associations(db)

    unassociated = _get_unassociated_problem_count(db)

    admin_associations = _get_admin_topic_associations(db)

    platform_counts = _get_platform_problem_counts(db)

    total_single_or_multi = (
        total_problems - unassociated
    )

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "read_only": True,
        "catalog": {
            "total_problems": total_problems,
            "problems_by_platform": platform_counts,
            "total_topic_associations": total_associations,
            "problems_with_at_least_one_topic": (
                total_single_or_multi
            ),
            "problems_without_topics": unassociated,
        },
        "multi_topic": {
            "problems_with_multiple_topics": multi_topic["total"],
            "by_platform": multi_topic["by_platform"],
        },
        "topic_association_counts": topic_counts,
        "duplicate_associations": {
            "count": len(duplicates),
            "examples": duplicates[:50],
        },
        "excluded_admin_topic_associations": (
            admin_associations
        ),
        "checks": {
            "no_duplicate_associations": (
                len(duplicates) == 0
            ),
            "no_unassociated_problems": (
                unassociated == 0
            ),
            "no_admin_topic_associations": (
                len(admin_associations) == 0
            ),
        },
    }

    report["checks"]["all_checks_passed"] = all(
        report["checks"].values()
    )

    return report


def main():
    db = SessionLocal()

    try:
        # Start the transaction with READ ONLY before
        # executing any database query.
        db.execute(
            text("SET TRANSACTION READ ONLY")
        )

        report = run_verification(db)

        print(
            json.dumps(
                report,
                indent=2,
                ensure_ascii=False,
            )
        )

        print(
            "\nVerification completed in read-only mode."
        )

        if not report["checks"]["all_checks_passed"]:
            print(
                "\nWARNING: One or more verification checks "
                "did not pass."
            )

    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    main()
