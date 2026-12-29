from collections import defaultdict
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.database.models import PlatformAccount, User
from recommender.database.platform_profile_models import PlatformProfileSnapshot
from recommender.integrations.codeforces.client import (
    fetch_all_user_submissions,
    fetch_user_info,
    fetch_user_rating_history,
)
from recommender.users.platform_service import get_platform_account


def _get_owned_codeforces_account(
    db: Session, user: User, account_id: UUID
) -> PlatformAccount:
    account = get_platform_account(db, user, account_id)
    if account.platform.lower() != "codeforces":
        raise ValueError(
            "The selected platform account is not a Codeforces account."
        )
    if not account.is_active:
        raise ValueError("This Codeforces account is disconnected.")
    return account


def _summarize_problem_outcomes(
    submissions: list[dict],
    history_complete: bool,
) -> list[dict]:
    """Create conservative per-problem outcomes from the scanned submissions.

    An accepted submission is positive evidence of a solved problem. A problem
    with submissions but no accepted verdict is only labelled not-solved when
    the complete submission history was scanned. In a capped scan it remains
    attempted_unknown because an older accepted submission may be outside the
    scanned window.
    """
    grouped: dict[str, dict] = {}

    for submission in submissions:
        if not isinstance(submission, dict):
            continue

        problem = submission.get("problem") or {}
        contest_id = problem.get("contestId")
        problem_index = problem.get("index")
        if contest_id is None or not problem_index:
            continue

        external_id = f"{contest_id}-{problem_index}"
        timestamp = submission.get("creationTimeSeconds")
        verdict = submission.get("verdict")
        item = grouped.setdefault(external_id, {
            "external_problem_id": external_id,
            "contest_id": int(contest_id),
            "problem_index": str(problem_index),
            "title": problem.get("name"),
            "rating": problem.get("rating"),
            "tags": problem.get("tags") if isinstance(problem.get("tags"), list) else [],
            "submission_count": 0,
            "accepted": False,
            "first_submission_at": timestamp,
            "last_submission_at": timestamp,
        })

        item["submission_count"] += 1
        item["accepted"] = item["accepted"] or verdict == "OK"

        if timestamp is not None:
            if item["first_submission_at"] is None or timestamp < item["first_submission_at"]:
                item["first_submission_at"] = timestamp
            if item["last_submission_at"] is None or timestamp > item["last_submission_at"]:
                item["last_submission_at"] = timestamp

    outcomes = []
    for item in grouped.values():
        if item["accepted"]:
            status = "solved"
        elif history_complete:
            status = "attempted_not_solved"
        else:
            status = "attempted_unknown"

        outcomes.append({
            **item,
            "status": status,
        })

    outcomes.sort(key=lambda item: item["external_problem_id"])
    return outcomes


def sync_codeforces_profile(
    db: Session, user: User, account_id: UUID
) -> PlatformProfileSnapshot:
    account = _get_owned_codeforces_account(db, user, account_id)
    handle = account.platform_username

    try:
        profile = fetch_user_info(handle)
        submission_result = fetch_all_user_submissions(handle)
        submissions = submission_result["submissions"]
        rating_history = fetch_user_rating_history(handle)
        accepted = [
            item for item in submissions if item.get("verdict") == "OK"
        ]
        solved_ids = set()
        for submission in accepted:
            problem = submission.get("problem") or {}
            contest_id = problem.get("contestId")
            problem_index = problem.get("index")
            if contest_id is not None and problem_index:
                solved_ids.add(f"{contest_id}-{problem_index}")

        history_complete = bool(submission_result["history_complete"])
        per_problem_outcomes = _summarize_problem_outcomes(
            submissions,
            history_complete=history_complete,
        )
        outcome_counts = {
            "solved": sum(item["status"] == "solved" for item in per_problem_outcomes),
            "attempted_not_solved": sum(
                item["status"] == "attempted_not_solved"
                for item in per_problem_outcomes
            ),
            "attempted_unknown": sum(
                item["status"] == "attempted_unknown"
                for item in per_problem_outcomes
            ),
        }

        now = datetime.now(timezone.utc)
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
            "history_complete": history_complete,
            "scan_limit": submission_result["scan_limit"],
            "rating_history": rating_history[-100:],
            "problem_history_schema_version": 1,
            "per_problem_outcomes": per_problem_outcomes,
            "per_problem_outcome_counts": outcome_counts,
        }
        snapshot = PlatformProfileSnapshot(
            platform_account_id=account.id,
            total_solved=len(solved_ids),
            submissions_scanned=submission_result["submissions_scanned"],
            accepted_submissions=len(accepted),
            current_rating=profile.get("rating"),
            max_rating=profile.get("maxRating"),
            current_rank=profile.get("rank"),
            max_rank=profile.get("maxRank"),
            contest_count=len(rating_history),
            metrics=metrics,
            fetched_at=now,
        )
        if profile.get("userId") is not None:
            account.external_user_id = str(profile["userId"])
        if not account.profile_url:
            account.profile_url = (
                f"https://codeforces.com/profile/{handle}"
            )
        account.last_synced_at = now
        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)
        return snapshot
    except Exception:
        db.rollback()
        raise


def get_codeforces_history(
    db: Session, user: User, account_id: UUID, limit: int = 30
) -> tuple[PlatformAccount, list[PlatformProfileSnapshot]]:
    account = _get_owned_codeforces_account(db, user, account_id)
    statement = (
        select(PlatformProfileSnapshot)
        .where(PlatformProfileSnapshot.platform_account_id == account.id)
        .order_by(PlatformProfileSnapshot.fetched_at.desc())
        .limit(limit)
    )
    return account, list(db.scalars(statement).all())
