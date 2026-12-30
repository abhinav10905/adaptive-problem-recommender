from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from recommender.database.base import Base
from recommender.database.models import PlatformAccount, User
from recommender.users import platform_verification


def _session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine, Session(engine)


def test_platform_ownership_challenge_is_hashed_and_can_be_verified(monkeypatch):
    engine, db = _session()
    try:
        user = User(
            username="platform-owner",
            email="platform-owner@example.com",
            password_hash="test-only",
        )
        db.add(user)
        db.flush()
        account = PlatformAccount(
            user_id=user.id,
            platform="codeforces",
            platform_username="platform-owner",
            is_active=True,
            is_verified=False,
        )
        db.add(account)
        db.commit()

        challenge = platform_verification.create_verification_challenge(
            db, user, account.id
        )
        db.refresh(account)

        assert challenge["token"].startswith("APR-VERIFY-")
        assert account.verification_token_hash != challenge["token"]
        assert len(account.verification_token_hash) == 64

        monkeypatch.setattr(
            platform_verification,
            "_fetch_profile_text",
            lambda selected_account: challenge["token"],
        )
        result = platform_verification.verify_platform_account_ownership(
            db, user, account.id
        )

        assert result["is_verified"] is True
        db.refresh(account)
        assert account.is_verified is True
        assert account.verification_token_hash is None
        assert account.verification_expires_at is None
    finally:
        db.close()
        engine.dispose()


def test_platform_ownership_verification_rejects_unsupported_platform():
    engine, db = _session()
    try:
        user = User(
            username="unsupported-owner",
            email="unsupported-owner@example.com",
            password_hash="test-only",
        )
        db.add(user)
        db.flush()
        account = PlatformAccount(
            user_id=user.id,
            platform="codechef",
            platform_username="unsupported-owner",
            is_active=True,
            is_verified=False,
        )
        db.add(account)
        db.commit()

        try:
            platform_verification.create_verification_challenge(
                db, user, account.id
            )
        except ValueError as error:
            assert "only for LeetCode and Codeforces" in str(error)
        else:
            raise AssertionError("Expected unsupported platform to be rejected")
    finally:
        db.close()
        engine.dispose()
