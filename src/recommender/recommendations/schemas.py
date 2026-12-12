
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class RecommendedProblem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    platform: str
    external_problem_id: str
    title: str
    problem_url: str | None
    difficulty: str


class DifficultyRecommendationResponse(BaseModel):
    topic_id: UUID
    topic_name: str

    mastery_score: float
    accuracy_percentage: float

    recent_attempts: int
    recent_solved: int
    recent_accuracy_percentage: float

    recommended_difficulty: str
    recommendation_reason: str

    problems: list[RecommendedProblem]

from datetime import date, datetime


class RevisionProblem(BaseModel):
    problem_id: UUID
    platform: str
    external_problem_id: str
    title: str
    problem_url: str | None
    difficulty: str

    topic_names: list[str]

    is_solved: bool
    last_attempted_at: datetime
    days_since_last_attempt: int

    review_interval_days: int
    next_review_at: datetime
    is_due: bool

    revision_reason: str


class RevisionRecommendationResponse(BaseModel):
    plan_date: date
    total_revision_problems: int
    due_problems: int
    upcoming_problems: int
    problems: list[RevisionProblem]
