
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.users.routes import get_current_user

from recommender.integrations.codeforces.client import (
    CodeforcesAPIError,
    CodeforcesUserNotFoundError,
)
from recommender.integrations.codeforces.schemas import (
    CodeforcesHistoryResponse,
    CodeforcesSnapshotResponse,
    CodeforcesSyncResponse,
)
from recommender.integrations.codeforces.service import (
    get_codeforces_history,
    sync_codeforces_profile,
)


router = APIRouter(
    prefix="/integrations/codeforces",
    tags=["Codeforces Integration"],
)


@router.post(
    "/{account_id}/sync",
    response_model=CodeforcesSyncResponse,
)
def sync_codeforces_account(
    account_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        snapshot = sync_codeforces_profile(
            db=db,
            user=current_user,
            account_id=account_id,
        )

        # Read the persisted verification status. Sync does not
        # change ownership verification.
        account, _ = get_codeforces_history(
            db=db,
            user=current_user,
            account_id=account_id,
            limit=1,
        )

        return CodeforcesSyncResponse(
            account_id=account.id,
            platform="codeforces",
            platform_username=account.platform_username,
            is_verified=account.is_verified,
            snapshot=CodeforcesSnapshotResponse.model_validate(
                snapshot
            ),
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except CodeforcesUserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except CodeforcesAPIError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.get(
    "/{account_id}/history",
    response_model=CodeforcesHistoryResponse,
)
def get_codeforces_account_history(
    account_id: UUID,
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        account, snapshots = get_codeforces_history(
            db=db,
            user=current_user,
            account_id=account_id,
            limit=limit,
        )

        return CodeforcesHistoryResponse(
            account_id=account.id,
            platform="codeforces",
            platform_username=account.platform_username,
            snapshots=[
                CodeforcesSnapshotResponse.model_validate(snapshot)
                for snapshot in snapshots
            ],
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
