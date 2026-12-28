"""Ownership verification for LeetCode and Codeforces profiles."""

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from recommender.database.models import PlatformAccount, User
from recommender.users.platform_service import get_platform_account

CHALLENGE_LIFETIME = timedelta(minutes=30)
REQUEST_COOLDOWN = timedelta(seconds=60)
MAX_VERIFICATION_ATTEMPTS = 5
TOKEN_PATTERN = re.compile(r"APR-VERIFY-[A-Za-z0-9_-]{20,}")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _get_verifiable_account(
    db: Session, user: User, account_id: UUID
) -> PlatformAccount:
    account = get_platform_account(db, user, account_id)
    platform = account.platform.strip().lower()
    if platform not in {"leetcode", "codeforces"}:
        raise ValueError(
            "Ownership verification is currently supported only for LeetCode and Codeforces."
        )
    if not account.is_active:
        raise ValueError("This platform account is disconnected.")
    return account


def create_verification_challenge(
    db: Session, user: User, account_id: UUID
) -> dict:
    account = _get_verifiable_account(db, user, account_id)
    if account.is_verified:
        raise ValueError("This platform account is already verified.")

    now = _now()
    requested_at = account.verification_last_requested_at
    if requested_at is not None:
        if requested_at.tzinfo is None:
            requested_at = requested_at.replace(tzinfo=timezone.utc)
        retry_after = REQUEST_COOLDOWN - (now - requested_at)
        if retry_after.total_seconds() > 0:
            raise ValueError(
                f"Please wait {int(retry_after.total_seconds()) + 1} seconds before requesting another challenge."
            )

    token = "APR-VERIFY-" + secrets.token_urlsafe(32)
    account.verification_token_hash = _digest(token)
    account.verification_expires_at = now + CHALLENGE_LIFETIME
    account.verification_attempts = 0
    account.verification_last_requested_at = now

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    platform = account.platform.strip().lower()
    field = "About Me (aboutMe)" if platform == "leetcode" else "Organization"
    return {
        "account_id": str(account.id),
        "platform": platform,
        "platform_username": account.platform_username,
        "token": token,
        "expires_at": account.verification_expires_at.isoformat(),
        "instructions": (
            f"Open your {platform.title()} profile settings and append the exact token below "
            f"to the {field} field. Preserve any existing text, save the change, then return "
            "here and select Verify ownership."
        ),
    }


def _fetch_profile_text(account: PlatformAccount) -> str:
    platform = account.platform.strip().lower()
    if platform == "leetcode":
        from recommender.integrations.leetcode.client import (
            fetch_profile_about_me,
        )

        return fetch_profile_about_me(account.platform_username)
    if platform == "codeforces":
        from recommender.integrations.codeforces.client import fetch_user_info

        profile = fetch_user_info(account.platform_username)
        return str(profile.get("organization") or "")
    raise ValueError("Unsupported platform for ownership verification.")


def verify_platform_account_ownership(
    db: Session, user: User, account_id: UUID
) -> dict:
    account = _get_verifiable_account(db, user, account_id)
    if account.is_verified:
        return {"account_id": str(account.id), "is_verified": True}

    stored_hash = account.verification_token_hash
    expires_at = account.verification_expires_at
    if not stored_hash or not expires_at:
        raise ValueError("Generate a verification challenge first.")

    now = _now()
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if now >= expires_at:
        account.verification_token_hash = None
        account.verification_expires_at = None
        account.verification_attempts = 0
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
        raise ValueError("The verification challenge has expired. Generate a new one.")

    profile_text = _fetch_profile_text(account)
    matches = TOKEN_PATTERN.findall(profile_text)
    matched = any(
        hmac.compare_digest(_digest(candidate), stored_hash)
        for candidate in matches
    )

    if not matched:
        account.verification_attempts += 1
        attempts_left = max(
            0, MAX_VERIFICATION_ATTEMPTS - account.verification_attempts
        )
        if attempts_left == 0:
            account.verification_token_hash = None
            account.verification_expires_at = None
            account.verification_attempts = 0
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
        if attempts_left == 0:
            raise ValueError(
                "Verification failed too many times. Generate a new challenge."
            )
        raise ValueError(
            f"Verification token was not found on the public profile. {attempts_left} attempt(s) remain."
        )

    account.is_verified = True
    account.verification_token_hash = None
    account.verification_expires_at = None
    account.verification_attempts = 0
    account.verification_last_requested_at = None
    try:
        db.commit()
        db.refresh(account)
    except Exception:
        db.rollback()
        raise

    return {
        "account_id": str(account.id),
        "platform": account.platform,
        "platform_username": account.platform_username,
        "is_verified": True,
        "message": "Platform ownership verified successfully.",
    }
