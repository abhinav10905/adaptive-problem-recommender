
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import (
    PlatformStatistic,
    User,
)
from recommender.integrations.leetcode.client import (
    fetch_public_stats,
)
from recommender.users.platform_service import (
    get_platform_account,
)


def sync_leetcode_statistics(
    db: Session,
    user: User,
    account_id: UUID,
) -> PlatformStatistic:
    """
    Fetch and save a new LeetCode statistics snapshot.
    """

    account = get_platform_account(
        db,
        user,
        account_id,
    )

    if account.platform.lower() != "leetcode":
        raise ValueError(
            "The selected account is not a LeetCode account."
        )

    if not account.is_active:
        raise ValueError(
            "This LeetCode account is disconnected."
        )

    statistics = fetch_public_stats(
        account.platform_username
    )

    snapshot = PlatformStatistic(
        platform_account_id=account.id,
        **statistics,
    )

    account.last_synced_at = datetime.now(timezone.utc)

    try:
        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)

    except Exception:
        db.rollback()
        raise

    return snapshot


def get_leetcode_statistics_history(
    db: Session,
    user: User,
    account_id: UUID,
    limit: int = 30,
) -> list[PlatformStatistic]:
    """
    Return recent LeetCode statistics snapshots.
    """

    account = get_platform_account(
        db,
        user,
        account_id,
    )

    if account.platform.lower() != "leetcode":
        raise ValueError(
            "The selected account is not a LeetCode account."
        )

    statement = (
        select(PlatformStatistic)
        .where(
            PlatformStatistic.platform_account_id
            == account.id
        )
        .order_by(
            PlatformStatistic.fetched_at.desc()
        )
        .limit(limit)
    )

    return list(db.scalars(statement).all())


def get_leetcode_progress(
    db: Session,
    user: User,
    account_id: UUID,
    limit: int = 30,
) -> dict:
    """
    Compare the oldest and newest available LeetCode snapshots.
    """

    account = get_platform_account(
        db,
        user,
        account_id,
    )

    if account.platform.lower() != "leetcode":
        raise ValueError(
            "The selected account is not a LeetCode account."
        )

    statement = (
        select(PlatformStatistic)
        .where(
            PlatformStatistic.platform_account_id
            == account.id
        )
        .order_by(
            PlatformStatistic.fetched_at.desc()
        )
        .limit(limit)
    )

    snapshots = list(db.scalars(statement).all())

    if not snapshots:
        raise LookupError(
            "No LeetCode statistics history found. "
            "Sync statistics before requesting progress."
        )

    # Convert newest-first results into chronological order.
    snapshots.reverse()

    first = snapshots[0]
    latest = snapshots[-1]

    def calculate_change(old_value, new_value):
        if old_value is None or new_value is None:
            return None

        return new_value - old_value

    total_change = (
        latest.total_solved - first.total_solved
    )

    if len(snapshots) < 2:
        trend = "insufficient_data"
    elif total_change > 0:
        trend = "improved"
    elif total_change < 0:
        trend = "declined"
    else:
        trend = "unchanged"

    tracking_seconds = (
        latest.fetched_at - first.fetched_at
    ).total_seconds()

    tracking_days = round(
        tracking_seconds / 86400,
        2,
    )

    return {
        "account_id": account.id,
        "total_snapshots": len(snapshots),
        "first_snapshot": first,
        "latest_snapshot": latest,
        "changes": {
            "total_solved": total_change,
            "easy_solved": (
                latest.easy_solved - first.easy_solved
            ),
            "medium_solved": (
                latest.medium_solved - first.medium_solved
            ),
            "hard_solved": (
                latest.hard_solved - first.hard_solved
            ),
            "global_ranking": calculate_change(
                first.global_ranking,
                latest.global_ranking,
            ),
            "contest_rating": calculate_change(
                first.contest_rating,
                latest.contest_rating,
            ),
        },
        "tracking_days": tracking_days,
        "solved_trend": trend,
    }
