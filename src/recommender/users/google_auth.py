import logging
import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from recommender.core.config import settings
from recommender.core.security import hash_password
from recommender.database.connection import get_db
from recommender.database.google_identity_models import GoogleIdentity
from recommender.database.models import User
from recommender.users.schemas import TokenResponse
from recommender.users.service import create_user_token


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


class GoogleLoginRequest(BaseModel):
    credential: str = Field(min_length=100, max_length=10000)


def _new_username(db: Session, email: str) -> str:
    local_part = email.split("@", 1)[0]
    base = re.sub(r"[^A-Za-z0-9_.-]+", "_", local_part).strip("._-")
    if len(base) < 3:
        base = "apr_user"
    base = base[:45]

    candidate = base
    suffix = 0
    while db.scalar(select(User.id).where(User.username == candidate)):
        suffix += 1
        suffix_text = str(suffix)
        candidate = base[: 50 - len(suffix_text) - 1] + "_" + suffix_text

    return candidate


@router.post("/google", response_model=TokenResponse)
def google_login(
    payload: GoogleLoginRequest,
    db: Session = Depends(get_db),
):
    """Verify a Google ID token and sign in or create an APR user."""

    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in has not been configured by the application.",
        )

    try:
        claims = id_token.verify_oauth2_token(
            payload.credential,
            GoogleRequest(),
            settings.GOOGLE_CLIENT_ID,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google credential is invalid or expired.",
        ) from exc
    except GoogleAuthError as exc:
        logger.exception("Google token verification service failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to verify the Google sign-in response.",
        ) from exc

    google_sub = claims.get("sub")
    email = claims.get("email")
    email_verified = claims.get("email_verified")

    if (
        not isinstance(google_sub, str)
        or not google_sub
        or not isinstance(email, str)
        or not email
        or email_verified is not True
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google must provide a verified email address.",
        )

    normalized_email = email.strip().lower()

    identity = db.scalar(
        select(GoogleIdentity).where(
            GoogleIdentity.google_sub == google_sub
        )
    )

    if identity is not None:
        user = db.get(User, identity.user_id)
        if user is None:
            logger.error(
                "Google identity %s refers to a missing APR user",
                google_sub,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="The linked application account could not be found.",
            )
    else:
        user = db.scalar(
            select(User).where(
                func.lower(User.email) == normalized_email
            )
        )

        if user is not None:
            existing_identity = db.scalar(
                select(GoogleIdentity).where(
                    GoogleIdentity.user_id == user.id
                )
            )
            if existing_identity is not None:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "This APR account is already linked to a different "
                        "Google account. Sign in using its linked Google account."
                    ),
                )
        else:
            user = User(
                username=_new_username(db, normalized_email),
                email=normalized_email,
                # A random, undisclosed password hash keeps the existing
                # password column and password-login flow compatible.
                password_hash=hash_password(secrets.token_urlsafe(48)),
            )
            db.add(user)
            try:
                db.flush()
            except IntegrityError as exc:
                db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "An account with this email or generated username "
                        "already exists. Sign in with the existing account."
                    ),
                ) from exc

        db.add(
            GoogleIdentity(
                user_id=user.id,
                google_sub=google_sub,
            )
        )

        try:
            db.commit()
            db.refresh(user)
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "This Google identity could not be linked because it is "
                    "already associated with another APR account."
                ),
            ) from exc
        except Exception:
            db.rollback()
            logger.exception("Failed to persist Google identity")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to complete Google sign-in.",
            )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This APR account is inactive.",
        )

    return TokenResponse(
        access_token=create_user_token(user),
        token_type="bearer",
    )
