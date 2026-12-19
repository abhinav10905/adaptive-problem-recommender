
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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

    forecast_days: int = Field(ge=1, le=365)
    history_days: int = Field(ge=1, le=365)

    total_problems_attempted: int = Field(ge=0)
    total_problems_solved: int = Field(ge=0)

    recent_problems_attempted: int = Field(ge=0)
    recent_problems_solved: int = Field(ge=0)
    previous_period_solved: int = Field(ge=0)

    recent_daily_solve_rate: float = Field(ge=0)
    projected_additional_solved: int = Field(ge=0)
    projected_total_solved: int = Field(ge=0)

    recent_practice_minutes: int = Field(ge=0)
    average_daily_practice_minutes: float = Field(ge=0)

    daily_goal_minutes: int = Field(ge=0)
    daily_goal_completion_percentage: float = Field(ge=0)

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
