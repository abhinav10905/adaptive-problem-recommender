
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TopicProgressSnapshot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    topic_id: UUID
    topic_name: str
    mastery_score: float
    accuracy_percentage: float
    problems_attempted: int
    problems_solved: int


class ProgressPredictionResponse(BaseModel):
    generated_at: datetime

    forecast_days: int
    history_days: int

    total_problems_attempted: int
    total_problems_solved: int

    recent_problems_attempted: int
    recent_problems_solved: int
    previous_period_solved: int

    recent_daily_solve_rate: float
    projected_additional_solved: int
    projected_total_solved: int

    recent_practice_minutes: int
    average_daily_practice_minutes: float

    daily_goal_minutes: int
    daily_goal_completion_percentage: float

    progress_trend: Literal[
        "improving",
        "declining",
        "stable",
        "insufficient_data",
    ]

    data_confidence: Literal[
        "low",
        "moderate",
        "high",
    ]

    topics: list[TopicProgressSnapshot]
