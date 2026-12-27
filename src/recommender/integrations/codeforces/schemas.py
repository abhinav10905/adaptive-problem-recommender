
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CodeforcesSnapshotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    platform_account_id: UUID

    total_solved: int | None
    submissions_scanned: int | None
    accepted_submissions: int | None

    current_rating: float | None
    max_rating: float | None

    current_rank: str | None
    max_rank: str | None

    contest_count: int | None

    metrics: dict[str, Any]
    fetched_at: datetime


class CodeforcesSyncResponse(BaseModel):
    account_id: UUID
    platform: str
    platform_username: str
    is_verified: bool
    snapshot: CodeforcesSnapshotResponse


class CodeforcesHistoryResponse(BaseModel):
    account_id: UUID
    platform: str
    platform_username: str
    snapshots: list[CodeforcesSnapshotResponse]
