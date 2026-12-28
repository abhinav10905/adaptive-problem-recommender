from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from recommender.database.models import PlatformAccount, User


def _normalized(value: str) -> str:
    return value.strip().lower()


def _find_platform_handle(
    db: Session,
    platform: str,
    platform_username: str,
    exclude_account_id: UUID | None = None,
) -> PlatformAccount | None:
    statement = select(PlatformAccount).where(
        func.lower(func.trim(PlatformAccount.platform))
        == _normalized(platform),
        func.lower(func.trim(PlatformAccount.platform_username))
        == _normalized(platform_username),
    )

    if exclude_account_id is not None:
        statement = statement.where(
            PlatformAccount.id != exclude_account_id
        )

    return db.scalar(statement)


def get_platform_accounts(
    db: Session,
    user: User,
) -> list[PlatformAccount]:
    statement = (
        select(PlatformAccount)
        .where(PlatformAccount.user_id == user.id)
        .order_by(PlatformAccount.created_at.desc())
    )
    return list(db.scalars(statement).all())


def get_platform_account(
    db: Session,
    user: User,
    account_id: UUID,
) -> PlatformAccount:
    account = db.scalar(
        select(PlatformAccount).where(
            PlatformAccount.id == account_id,
            PlatformAccount.user_id == user.id,
        )
    )

    if account is None:
        raise LookupError("Platform account not found.")

    return account


def create_platform_account(
    db: Session,
    user: User,
    platform: str,
    platform_username: str,
    profile_url: str | None,
) -> PlatformAccount:
    platform = _normalized(platform)
    platform_username = platform_username.strip()

    existing = _find_platform_handle(
        db, platform, platform_username
    )

    if existing is not None:
        if existing.user_id != user.id:
            raise ValueError(
                "This platform handle is already connected "
                "to another application account."
            )

        if existing.is_active:
            raise ValueError(
                "This platform account is already connected."
            )

        existing.profile_url = profile_url
        existing.is_active = True
        existing.is_verified = False
        existing.last_synced_at = None
        existing.verification_token_hash = None
        existing.verification_expires_at = None
        existing.verification_attempts = 0
        existing.verification_last_requested_at = None

        try:
            db.commit()
            db.refresh(existing)
        except Exception:
            db.rollback()
            raise

        return existing

    account = PlatformAccount(
        user_id=user.id,
        platform=platform,
        platform_username=platform_username,
        profile_url=profile_url,
        is_verified=False,
        is_active=True,
    )

    try:
        db.add(account)
        db.commit()
        db.refresh(account)
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "This platform handle is already connected "
            "to another application account."
        ) from exc
    except Exception:
        db.rollback()
        raise

    return account


def update_platform_account(
    db: Session,
    user: User,
    account_id: UUID,
    updates: dict,
) -> PlatformAccount:
    account = get_platform_account(db, user, account_id)

    if not account.is_active:
        raise ValueError(
            "This platform account is disconnected."
        )

    if not updates:
        raise ValueError("No account information provided.")

    if "is_verified" in updates:
        raise ValueError(
            "Ownership verification cannot be changed through this endpoint."
        )

    new_username = updates.get("platform_username")

    if new_username is not None:
        new_username = new_username.strip()

        duplicate = _find_platform_handle(
            db,
            account.platform,
            new_username,
            exclude_account_id=account.id,
        )

        if duplicate is not None:
            raise ValueError(
                "This platform handle is already connected "
                "to another application account."
            )

        username_changed = (
            _normalized(new_username)
            != _normalized(account.platform_username)
        )

        updates["platform_username"] = new_username

        if username_changed:
            account.is_verified = False
            account.last_synced_at = None
            account.verification_token_hash = None
            account.verification_expires_at = None
            account.verification_attempts = 0
            account.verification_last_requested_at = None

    for field, value in updates.items():
        if field not in {"platform_username", "profile_url"}:
            raise ValueError(f"Unsupported account field: {field}")
        setattr(account, field, value)

    try:
        db.commit()
        db.refresh(account)
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "This platform handle is already connected "
            "to another application account."
        ) from exc
    except Exception:
        db.rollback()
        raise

    return account


def disconnect_platform_account(
    db: Session,
    user: User,
    account_id: UUID,
) -> PlatformAccount:
    account = get_platform_account(db, user, account_id)

    if not account.is_active:
        raise ValueError(
            "This platform account is already disconnected."
        )

    account.is_active = False
    account.is_verified = False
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

    return account