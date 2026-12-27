from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user

from recommender.integrations.codechef.client import (
    CodeChefAPIError,
    CodeChefUserNotFoundError,
)
from recommender.integrations.codechef.schemas import (
    CodeChefSyncResponse,
    CodeChefHistoryResponse,
)
from recommender.integrations.codechef.service import (
    sync_codechef_profile,
    get_codechef_history,
)


router = APIRouter(
    prefix="/integrations/codechef",
    tags=["CodeChef Integration"],
)

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post(
    "/{account_id}/sync",
    response_model=CodeChefSyncResponse,
)
def sync_codechef_account(
    account_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    try:
        account, snapshot = sync_codechef_profile(
            db=db,
            user=current_user,
            account_id=account_id,
        )

        return CodeChefSyncResponse(
            account_id=account.id,
            platform="codechef",
            platform_username=account.platform_username,
            is_verified=account.is_verified,
            snapshot=snapshot,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    except CodeChefUserNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )

    except CodeChefAPIError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to synchronize CodeChef profile.",
        )


@router.get(
    "/{account_id}/history",
    response_model=CodeChefHistoryResponse,
)
def codechef_account_history(
    account_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
    limit: int = Query(default=30, ge=1, le=100),
):
    try:
        account, snapshots = get_codechef_history(
            db=db,
            user=current_user,
            account_id=account_id,
            limit=limit,
        )

        return CodeChefHistoryResponse(
            account_id=account.id,
            platform="codechef",
            platform_username=account.platform_username,
            snapshots=snapshots,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )