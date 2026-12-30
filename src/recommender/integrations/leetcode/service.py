from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import PlatformStatistic, User
from recommender.database.platform_profile_models import PlatformProfileSnapshot
from recommender.integrations.leetcode.client import (
    fetch_public_stats,
    fetch_recent_accepted_submissions,
)
from recommender.users.platform_service import get_platform_account


def sync_leetcode_statistics(
    db: Session, user: User, account_id: UUID
) -> PlatformStatistic:
    """Fetch and save a public LeetCode statistics snapshot."""
    account = get_platform_account(db, user, account_id)
    if account.platform.lower() != "leetcode":
        raise ValueError(
            "The selected account is not a LeetCode account."
        )
    if not account.is_active:
        raise ValueError("This LeetCode account is disconnected.")

    # Public profile statistics can be imported for a linked profile.
    # is_verified remains false unless a real ownership proof is completed.
    statistics = fetch_public_stats(account.platform_username)
    try:
        recent_accepted = fetch_recent_accepted_submissions(
            account.platform_username,
            limit=20,
        )
        recent_history_error = None
    except Exception as error:
        # The recent-submission endpoint is supplementary. A temporary
        # failure must not prevent the established profile-stat sync.
        recent_accepted = []
        recent_history_error = type(error).__name__

    now = datetime.now(timezone.utc)
    snapshot = PlatformStatistic(
        platform_account_id=account.id, **statistics
    )
    profile_snapshot = PlatformProfileSnapshot(
        platform_account_id=account.id,
        total_solved=statistics["total_solved"],
        submissions_scanned=len(recent_accepted),
        accepted_submissions=len(recent_accepted),
        current_rating=statistics.get("contest_rating"),
        max_rating=None,
        current_rank=str(statistics["global_ranking"]) if statistics.get("global_ranking") is not None else None,
        max_rank=None,
        contest_count=None,
        metrics={
            "problem_history_schema_version": 1,
            "problem_history_kind": "recent_accepted_only",
            "history_complete": False,
            "history_limit": 20,
            "recent_accepted_problems": recent_accepted,
            "recent_history_error": recent_history_error,
        },
        fetched_at=now,
    )
    account.last_synced_at = now
    try:
        db.add(snapshot)
        db.add(profile_snapshot)
        db.commit()
        db.refresh(snapshot)
    except Exception:
        db.rollback()
        raise
    return snapshot


def get_leetcode_statistics_history(
    db: Session, user: User, account_id: UUID, limit: int = 30
) -> list[PlatformStatistic]:
    account = get_platform_account(db, user, account_id)
    if account.platform.lower() != "leetcode":
        raise ValueError(
            "The selected account is not a LeetCode account."
        )
    statement = (
        select(PlatformStatistic)
        .where(PlatformStatistic.platform_account_id == account.id)
        .order_by(PlatformStatistic.fetched_at.desc())
        .limit(limit)
    )
    return list(db.scalars(statement).all())


def get_leetcode_progress(
    db: Session, user: User, account_id: UUID, limit: int = 30
) -> dict:
    account = get_platform_account(db, user, account_id)
    if account.platform.lower() != "leetcode":
        raise ValueError(
            "The selected account is not a LeetCode account."
        )
    statement = (
        select(PlatformStatistic)
        .where(PlatformStatistic.platform_account_id == account.id)
        .order_by(PlatformStatistic.fetched_at.desc())
        .limit(limit)
    )
    snapshots = list(db.scalars(statement).all())
    if not snapshots:
        raise LookupError(
            "No LeetCode statistics history found. "
            "Sync statistics before requesting progress."
        )
    snapshots.reverse()
    first, latest = snapshots[0], snapshots[-1]

    def calculate_change(old_value, new_value):
        if old_value is None or new_value is None:
            return None
        return new_value - old_value

    total_change = latest.total_solved - first.total_solved
    if len(snapshots) < 2:
        trend = "insufficient_data"
    elif total_change > 0:
        trend = "improved"
    elif total_change < 0:
        trend = "declined"
    else:
        trend = "unchanged"
    tracking_days = round(
        (latest.fetched_at - first.fetched_at).total_seconds()
        / 86400,
        2,
    )
    return {
        "account_id": account.id,
        "total_snapshots": len(snapshots),
        "first_snapshot": first,
        "latest_snapshot": latest,
        "changes": {
            "total_solved": total_change,
            "easy_solved": latest.easy_solved - first.easy_solved,
            "medium_solved": latest.medium_solved - first.medium_solved,
            "hard_solved": latest.hard_solved - first.hard_solved,
            "global_ranking": calculate_change(
                first.global_ranking, latest.global_ranking
            ),
            "contest_rating": calculate_change(
                first.contest_rating, latest.contest_rating
            ),
        },
        "tracking_days": tracking_days,
        "solved_trend": trend,
    }
