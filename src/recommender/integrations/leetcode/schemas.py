
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class LeetCodeStatisticResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    platform_account_id: UUID

    total_solved: int
    easy_solved: int
    medium_solved: int
    hard_solved: int

    total_questions: int | None
    global_ranking: int | None
    contest_rating: float | None

    fetched_at: datetime


class LeetCodeSyncResponse(BaseModel):
    message: str
    statistics: LeetCodeStatisticResponse


class LeetCodeHistoryResponse(BaseModel):
    account_id: UUID
    total_snapshots: int
    history: list[LeetCodeStatisticResponse]


class LeetCodeProgressChanges(BaseModel):
    total_solved: int
    easy_solved: int
    medium_solved: int
    hard_solved: int
    global_ranking: int | None
    contest_rating: float | None


class LeetCodeProgressResponse(BaseModel):
    account_id: UUID
    total_snapshots: int

    first_snapshot: LeetCodeStatisticResponse
    latest_snapshot: LeetCodeStatisticResponse

    changes: LeetCodeProgressChanges

    tracking_days: float

    solved_trend: Literal[
        "improved",
        "declined",
        "unchanged",
        "insufficient_data",
    ]
