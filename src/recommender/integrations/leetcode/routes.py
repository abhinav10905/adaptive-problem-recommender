
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from recommender.database.connection import get_db
from recommender.database.models import User
from recommender.integrations.leetcode.client import (
    LeetCodeAPIError,
    LeetCodeUserNotFoundError,
)
from recommender.integrations.leetcode.schemas import (
    LeetCodeHistoryResponse,
    LeetCodeProgressResponse,
    LeetCodeStatisticResponse,
    LeetCodeSyncResponse,
)
from recommender.integrations.leetcode.service import (
    get_leetcode_progress,
    get_leetcode_statistics_history,
    sync_leetcode_statistics,
)
from recommender.users.routes import get_current_user


router = APIRouter(
    prefix="/integrations/leetcode",
    tags=["LeetCode Integration"],
)


@router.post(
    "/{account_id}/sync",
    response_model=LeetCodeSyncResponse,
    status_code=status.HTTP_200_OK,
)
def sync_statistics(
    account_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Fetch and save a new LeetCode statistics snapshot."""

    try:
        snapshot = sync_leetcode_statistics(
            db,
            current_user,
            account_id,
        )

        return LeetCodeSyncResponse(
            message="LeetCode statistics synchronized successfully.",
            statistics=snapshot,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except LeetCodeUserNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except LeetCodeAPIError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


@router.get(
    "/{account_id}/history",
    response_model=LeetCodeHistoryResponse,
)
def get_statistics_history(
    account_id: UUID,
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve historical LeetCode statistics snapshots."""

    try:
        history = get_leetcode_statistics_history(
            db,
            current_user,
            account_id,
            limit,
        )

        return LeetCodeHistoryResponse(
            account_id=account_id,
            total_snapshots=len(history),
            history=history,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc


@router.get(
    "/{account_id}/progress",
    response_model=LeetCodeProgressResponse,
)
def get_statistics_progress(
    account_id: UUID,
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compare historical LeetCode statistics and calculate progress."""

    try:
        return get_leetcode_progress(
            db,
            current_user,
            account_id,
            limit,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc
