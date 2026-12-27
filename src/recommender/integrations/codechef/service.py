
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import PlatformAccount, User
from recommender.database.platform_profile_models import (
    PlatformProfileSnapshot,
)
from recommender.users.platform_service import get_platform_account

from recommender.integrations.codechef.client import (
    fetch_codechef_profile,
)


def _get_owned_codechef_account(
    db: Session,
    user: User,
    account_id: UUID,
) -> PlatformAccount:
    account = get_platform_account(
        db,
        user,
        account_id,
    )

    if account.platform.lower() != "codechef":
        raise ValueError(
            "The selected platform account is not a CodeChef account."
        )

    if not account.is_active:
        raise ValueError(
            "This CodeChef account is disconnected."
        )

    return account


def sync_codechef_profile(
    db: Session,
    user: User,
    account_id: UUID,
) -> tuple[PlatformAccount, PlatformProfileSnapshot]:
    account = _get_owned_codechef_account(
        db,
        user,
        account_id,
    )

    profile = fetch_codechef_profile(
        account.platform_username
    )

    now = datetime.now(timezone.utc)

    metrics = {
        "handle": profile["handle"],
        "profile_url": profile["profile_url"],
        "country_rank": profile["country_rank"],
        "dsa_rating": profile["dsa_rating"],
        "dsa_max_rating": profile["dsa_max_rating"],
        "dsa_contest_count": profile["dsa_contest_count"],
        "contest_history": profile["contest_history"],
    }

    snapshot = PlatformProfileSnapshot(
        platform_account_id=account.id,
        total_solved=profile["total_solved"],
        submissions_scanned=None,
        accepted_submissions=None,
        current_rating=profile["current_rating"],
        max_rating=profile["max_rating"],
        current_rank=None,
        max_rank=None,
        contest_count=profile["contest_count"],
        metrics=metrics,
        fetched_at=now,
    )

    try:
        account.is_verified = True
        account.profile_url = profile["profile_url"]
        account.last_synced_at = now

        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)

        return account, snapshot

    except Exception:
        db.rollback()
        raise


def get_codechef_history(
    db: Session,
    user: User,
    account_id: UUID,
    limit: int = 30,
) -> tuple[PlatformAccount, list[PlatformProfileSnapshot]]:
    account = _get_owned_codechef_account(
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
