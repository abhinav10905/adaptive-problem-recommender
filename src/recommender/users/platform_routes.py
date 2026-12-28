from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user
from recommender.users.platform_schemas import (
    PlatformAccountCreate,
    PlatformAccountUpdate,
    PlatformAccountResponse,
)
from recommender.users.platform_service import (
    get_platform_accounts,
    get_platform_account,
    create_platform_account,
    update_platform_account,
    disconnect_platform_account,
)
from recommender.users.platform_verification import (
    create_verification_challenge,
    verify_platform_account_ownership,
)
from recommender.integrations.leetcode.client import LeetCodeAPIError
from recommender.integrations.codeforces.client import CodeforcesAPIError


router = APIRouter(
    prefix="/users/me/platform-accounts",
    tags=["Platform Accounts"],
)

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("", response_model=PlatformAccountResponse,
             status_code=status.HTTP_201_CREATED)
def connect_platform_account(
    account_data: PlatformAccountCreate, db: DbSession,
    current_user: CurrentUser,
):
    try:
        return create_platform_account(
            db=db, user=current_user, platform=account_data.platform,
            platform_username=account_data.platform_username,
            profile_url=account_data.profile_url,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except Exception:
        raise HTTPException(
            status_code=500, detail="Unable to connect platform account."
        )


@router.get("", response_model=list[PlatformAccountResponse])
def list_platform_accounts(db: DbSession, current_user: CurrentUser):
    return get_platform_accounts(db, current_user)


@router.get("/{account_id}", response_model=PlatformAccountResponse)
def retrieve_platform_account(
    account_id: UUID, db: DbSession, current_user: CurrentUser,
):
    try:
        return get_platform_account(db, current_user, account_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))


@router.patch("/{account_id}", response_model=PlatformAccountResponse)
def edit_platform_account(
    account_id: UUID, account_data: PlatformAccountUpdate,
    db: DbSession, current_user: CurrentUser,
):
    try:
        return update_platform_account(
            db=db, user=current_user, account_id=account_id,
            updates=account_data.model_dump(exclude_unset=True),
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except Exception:
        raise HTTPException(
            status_code=500, detail="Unable to update platform account."
        )


@router.post("/{account_id}/verification-challenge")
def generate_ownership_challenge(
    account_id: UUID, db: DbSession, current_user: CurrentUser,
):
    try:
        return create_verification_challenge(db, current_user, account_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.post("/{account_id}/verify")
def verify_ownership(
    account_id: UUID, db: DbSession, current_user: CurrentUser,
):
    try:
        return verify_platform_account_ownership(
            db, current_user, account_id
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except (LeetCodeAPIError, CodeforcesAPIError) as error:
        raise HTTPException(status_code=502, detail=str(error))


@router.delete("/{account_id}")
def remove_platform_account(
    account_id: UUID, db: DbSession, current_user: CurrentUser,
):
    try:
        disconnect_platform_account(db, current_user, account_id)
        return {"message": "Platform account disconnected successfully."}
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except Exception:
        raise HTTPException(
            status_code=500, detail="Unable to disconnect platform account."
        )
