from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AnalyticsOverview(BaseModel):
    total_attempts: int
    unique_problems_attempted: int
    solved_attempts: int
    unsolved_attempts: int
    accuracy_percentage: float


class DailyActivity(BaseModel):
    activity_date: date
    attempts: int
    solved: int


class DifficultyAnalytics(BaseModel):
    difficulty: str
    attempts: int
    solved: int
    accuracy_percentage: float


class TopicAnalytics(BaseModel):
    topic_id: UUID
    topic_name: str
    mastery_score: float
    problems_attempted: int
    problems_solved: int
    accuracy_percentage: float
    last_practiced_at: datetime | None


class TimeAnalytics(BaseModel):
    total_time_minutes: float
    total_time_hours: float
    timed_attempts: int
    average_time_per_attempt: float


class RecentActivity(BaseModel):
    attempt_id: UUID
    problem_id: UUID
    problem_title: str
    platform: str
    difficulty: str
    is_solved: bool
    attempts_count: int
    time_taken_minutes: float | None
    attempted_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AnalyticsResponse(BaseModel):
    period_days: int
    overview: AnalyticsOverview
    daily_activity: list[DailyActivity]
    difficulty_breakdown: list[DifficultyAnalytics]
    topic_performance: list[TopicAnalytics]
    time_analysis: TimeAnalytics
    recent_activity: list[RecentActivity]