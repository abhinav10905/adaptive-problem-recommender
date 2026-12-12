
from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DailyPlanProblem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    problem_id: UUID
    platform: str
    external_problem_id: str
    title: str
    problem_url: str | None
    difficulty: str
    topic_id: UUID
    topic_name: str
    estimated_time_minutes: int
    recommendation_reason: str


class DailyPlanResponse(BaseModel):
    plan_date: date
    daily_goal_minutes: int
    total_estimated_minutes: int
    total_problems: int
    problems: list[DailyPlanProblem]
    message: str
