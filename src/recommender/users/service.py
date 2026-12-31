
from sqlalchemy import select
from sqlalchemy.orm import Session

from recommender.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from recommender.database.models import (
    User,
    UserPreference,
)
from recommender.users.schemas import (
    UserRegister,
    UserProfileUpdate,
    UserPreferenceUpdate,
)


# -------------------------
# Authentication services
# -------------------------

def register_user(db: Session, user_data: UserRegister) -> User:
    """Register a new user."""

    username = user_data.username.strip()
    if len(username) < 3:
        raise ValueError("Username must contain at least 3 characters.")

    email = str(user_data.email).strip().lower()

    existing_username = db.scalar(
        select(User).where(
            User.username == username
        )
    )

    if existing_username:
        raise ValueError("Username is already registered.")

    existing_email = db.scalar(
        select(User).where(
            User.email == email
        )
    )

    if existing_email:
        raise ValueError("Email is already registered.")

    new_user = User(
        username=username,
        email=email,
        password_hash=hash_password(user_data.password),
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except Exception:
        db.rollback()
        raise

    return new_user


def authenticate_user(
    db: Session,
    email: str,
    password: str
) -> User | None:
    """Authenticate a user using email and password."""

    normalized_email = email.strip().lower()
    if not normalized_email or not password:
        return None

    user = db.scalar(
        select(User).where(
            User.email == normalized_email
        )
    )

    if user is None:
        return None

    if not user.is_active:
        return None

    if not verify_password(password, user.password_hash):
        return None

    return user


def create_user_token(user: User) -> str:
    """Generate an access token for an authenticated user."""

    return create_access_token(subject=str(user.id))


# -------------------------
# User profile services
# -------------------------

def update_user_profile(
    db: Session,
    user: User,
    profile_data: UserProfileUpdate
) -> User:
    """Update username and email."""

    updates = profile_data.model_dump(exclude_unset=True)

    if not updates:
        raise ValueError("No profile information provided.")

    if "username" in updates:
        username = updates["username"]

        if username is None:
            raise ValueError("Username cannot be null.")

        existing_username = db.scalar(
            select(User).where(
                User.username == username,
                User.id != user.id
            )
        )

        if existing_username:
            raise ValueError("Username is already in use.")

        user.username = username

    if "email" in updates:
        email = updates["email"]

        if email is None:
            raise ValueError("Email cannot be null.")

        email = str(email).lower()

        existing_email = db.scalar(
            select(User).where(
                User.email == email,
                User.id != user.id
            )
        )

        if existing_email:
            raise ValueError("Email is already in use.")

        user.email = email

    try:
        db.commit()
        db.refresh(user)
    except Exception:
        db.rollback()
        raise

    return user


# -------------------------
# User preference services
# -------------------------

def get_user_preferences(
    db: Session,
    user: User
) -> UserPreference:
    """Retrieve or create default user preferences."""

    preferences = db.scalar(
        select(UserPreference).where(
            UserPreference.user_id == user.id
        )
    )

    if preferences is None:
        preferences = UserPreference(
            user_id=user.id,
            daily_goal_minutes=60,
            preferred_language="Python"
        )

        try:
            db.add(preferences)
            db.commit()
            db.refresh(preferences)
        except Exception:
            db.rollback()
            raise

    return preferences


def update_user_preferences(
    db: Session,
    user: User,
    preference_data: UserPreferenceUpdate
) -> UserPreference:
    """Update daily goal and preferred language."""

    preferences = get_user_preferences(db, user)

    preferences.daily_goal_minutes = (
        preference_data.daily_goal_minutes
    )

    preferences.preferred_language = (
        preference_data.preferred_language.strip()
    )

    if len(preferences.preferred_language) < 2:
        raise ValueError("Preferred language must contain at least 2 characters.")

    try:
        db.commit()
        db.refresh(preferences)
    except Exception:
        db.rollback()
        raise

    return preferences
