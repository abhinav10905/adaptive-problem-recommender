
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import PlatformAccount, User
from recommender.database.platform_profile_models import (
    PlatformProfileSnapshot,
)
from recommender.users.platform_service import get_platform_account

from recommender.integrations.hackerrank.client import (
    fetch_hackerrank_profile,
)


def _get_owned_hackerrank_account(
    db: Session,
    user: User,
    account_id: UUID,
) -> PlatformAccount:
    account = get_platform_account(
        db,
        user,
        account_id,
    )

    if account.platform.lower() != "hackerrank":
        raise ValueError(
            "The selected platform account is not a HackerRank account."
        )

    if not account.is_active:
        raise ValueError(
            "This HackerRank account is disconnected."
        )

    return account


def sync_hackerrank_profile(
    db: Session,
    user: User,
    account_id: UUID,
) -> tuple[PlatformAccount, PlatformProfileSnapshot]:
    account = _get_owned_hackerrank_account(
        db,
        user,
        account_id,
    )

    profile = fetch_hackerrank_profile(
        account.platform_username
    )

    now = datetime.now(timezone.utc)

    metrics = {
        "handle": profile["handle"],
        "profile_url": profile["profile_url"],
        "hacker_id": profile["hacker_id"],
        "country": profile["country"],
        "created_at": profile["created_at"],
        "level": profile["level"],
        "title": profile["title"],
        "languages": profile["languages"],
        "website": profile["website"],
        "short_bio": profile["short_bio"],
        "track_scores": profile["track_scores"],
        "badges": profile["badges"],
        "contest_participation": profile[
            "contest_participation"
        ],
        "rating_history": profile["rating_history"],
        "submission_history": profile["submission_history"],
        "recent_challenges": profile["recent_challenges"],
    }

    snapshot = PlatformProfileSnapshot(
        platform_account_id=account.id,
        total_solved=None,
        submissions_scanned=None,
        accepted_submissions=None,
        current_rating=None,
        max_rating=None,
        current_rank=None,
        max_rank=None,
        contest_count=profile["contest_count"],
        metrics=metrics,
        fetched_at=now,
    )

    try:
        account.is_verified = True
        account.profile_url = profile["profile_url"]

        if profile["hacker_id"] is not None:
            account.external_user_id = str(
                profile["hacker_id"]
            )

        account.last_synced_at = now

        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)

        return account, snapshot

    except Exception:
        db.rollback()
        raise


def get_hackerrank_history(
    db: Session,
    user: User,
    account_id: UUID,
    limit: int = 30,
) -> tuple[PlatformAccount, list[PlatformProfileSnapshot]]:
    account = _get_owned_hackerrank_account(
        db,
        user,
        account_id,
    )

    statement = (
        select(PlatformProfileSnapshot)
        .where(
            PlatformProfileSnapshot.platform_account_id
            == account.id
        )
        .order_by(
            PlatformProfileSnapshot.fetched_at.desc()
        )
        .limit(limit)
    )

    snapshots = list(db.scalars(statement).all())

    return account, snapshots
