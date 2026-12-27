
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import PlatformAccount, User
from recommender.database.platform_profile_models import (
    PlatformProfileSnapshot,
)
from recommender.integrations.codeforces.client import (
    fetch_all_user_submissions,
    fetch_user_info,
    fetch_user_rating_history,
)
from recommender.users.platform_service import get_platform_account


def _get_owned_codeforces_account(
    db: Session,
    user: User,
    account_id: UUID,
) -> PlatformAccount:
    account = get_platform_account(
        db,
        user,
        account_id,
    )

    if account.platform != "codeforces":
        raise ValueError(
            "The selected platform account is not a Codeforces account."
        )

    if not account.is_active:
        raise ValueError(
            "This Codeforces account is disconnected."
        )

    return account


def sync_codeforces_profile(
    db: Session,
    user: User,
    account_id: UUID,
) -> PlatformProfileSnapshot:
    account = _get_owned_codeforces_account(
        db,
        user,
        account_id,
    )

    handle = account.platform_username

    try:
        profile = fetch_user_info(handle)

        submission_result = fetch_all_user_submissions(handle)
        submissions = submission_result["submissions"]

        rating_history = fetch_user_rating_history(handle)

        accepted_submissions = [
            submission
            for submission in submissions
            if submission.get("verdict") == "OK"
        ]

        solved_problem_ids = set()

        for submission in accepted_submissions:
            problem = submission.get("problem") or {}

            contest_id = problem.get("contestId")
            problem_index = problem.get("index")

            if contest_id is not None and problem_index:
                solved_problem_ids.add(
                    f"{contest_id}-{problem_index}"
                )

        recent_rating_history = rating_history[-100:]

        metrics = {
            "handle": handle,
            "first_name": profile.get("firstName"),
            "last_name": profile.get("lastName"),
            "country": profile.get("country"),
            "city": profile.get("city"),
            "organization": profile.get("organization"),
            "contribution": profile.get("contribution"),
            "friend_of_count": profile.get("friendOfCount"),
            "last_online_time_seconds": profile.get(
                "lastOnlineTimeSeconds"
            ),
            "registration_time_seconds": profile.get(
                "registrationTimeSeconds"
            ),
            "history_complete": submission_result[
                "history_complete"
            ],
            "scan_limit": submission_result["scan_limit"],
            "rating_history": recent_rating_history,
        }

        snapshot = PlatformProfileSnapshot(
            platform_account_id=account.id,
            total_solved=len(solved_problem_ids),
            submissions_scanned=submission_result[
                "submissions_scanned"
            ],
            accepted_submissions=len(accepted_submissions),
            current_rating=profile.get("rating"),
            max_rating=profile.get("maxRating"),
            current_rank=profile.get("rank"),
            max_rank=profile.get("maxRank"),
            contest_count=len(rating_history),
            metrics=metrics,
            fetched_at=datetime.now(timezone.utc),
        )

        account.is_verified = True

        if profile.get("userId") is not None:
            account.external_user_id = str(profile["userId"])

        if not account.profile_url:
            account.profile_url = (
                f"https://codeforces.com/profile/{handle}"
            )

        account.last_synced_at = datetime.now(timezone.utc)

        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)

        return snapshot

    except Exception:
        db.rollback()
        raise


def get_codeforces_history(
    db: Session,
    user: User,
    account_id: UUID,
    limit: int = 30,
) -> tuple[PlatformAccount, list[PlatformProfileSnapshot]]:
    account = _get_owned_codeforces_account(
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
