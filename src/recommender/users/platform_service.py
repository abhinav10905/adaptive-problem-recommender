
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from recommender.database.models import (
    PlatformAccount,
    User,
)



def get_platform_accounts(
    db: Session,
    user: User,
) -> list[PlatformAccount]:
    """Return all platform accounts belonging to the user."""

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
    """Return one platform account owned by the user."""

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
    """Create or reactivate a platform account."""

    existing_account = db.scalar(
        select(PlatformAccount).where(
            PlatformAccount.user_id == user.id,
            PlatformAccount.platform == platform,
            PlatformAccount.platform_username == platform_username,
        )
    )

    if existing_account is not None:
        if existing_account.is_active:
            raise ValueError(
                "This platform account is already connected."
            )

        existing_account.profile_url = profile_url
        existing_account.is_active = True
        existing_account.is_verified = False
        existing_account.last_synced_at = None

        try:
            db.commit()
            db.refresh(existing_account)
        except Exception:
            db.rollback()
            raise

        return existing_account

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
    except IntegrityError:
        db.rollback()
        raise ValueError(
            "This platform account already exists."
        )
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
    """Update a connected platform account."""

    account = get_platform_account(
        db,
        user,
        account_id,
    )

    if not account.is_active:
        raise ValueError(
            "This platform account is disconnected."
        )

    if not updates:
        raise ValueError("No account information provided.")

    new_username = updates.get("platform_username")

    if new_username is not None:
        duplicate = db.scalar(
            select(PlatformAccount).where(
                PlatformAccount.user_id == user.id,
                PlatformAccount.platform == account.platform,
                PlatformAccount.platform_username == new_username,
                PlatformAccount.id != account.id,
            )
        )

        if duplicate is not None:
            raise ValueError(
                "This platform username is already connected."
            )

    for field, value in updates.items():
        setattr(account, field, value)

    try:
        db.commit()
        db.refresh(account)
    except IntegrityError:
        db.rollback()
        raise ValueError(
            "This platform account conflicts with an existing account."
        )
    except Exception:
        db.rollback()
        raise

    return account


def disconnect_platform_account(
    db: Session,
    user: User,
    account_id: UUID,
) -> PlatformAccount:
    """Disconnect an account without deleting its database record."""

    account = get_platform_account(
        db,
        user,
        account_id,
    )

    if not account.is_active:
        raise ValueError(
            "This platform account is already disconnected."
        )

    account.is_active = False
    account.is_verified = False

    try:
        db.commit()
        db.refresh(account)
    except Exception:
        db.rollback()
        raise

    return account
