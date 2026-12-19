
from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
)


class TopicCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return value.strip()


class TopicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str | None
    created_at: datetime


class CodingProblemCreate(BaseModel):
    platform: str = Field(min_length=2, max_length=30)
    external_problem_id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=255)
    problem_url: HttpUrl | None = None
    difficulty: str
    topic_ids: list[UUID] = Field(min_length=1)

    @field_validator("platform", "external_problem_id", "title")
    @classmethod
    def clean_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, value: str) -> str:
        normalized = value.strip().capitalize()

        if normalized not in {"Easy", "Medium", "Hard"}:
            raise ValueError(
                "Difficulty must be Easy, Medium, or Hard."
            )

        return normalized


class CodingProblemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    platform: str
    external_problem_id: str
    title: str
    problem_url: str | None
    difficulty: str
    created_at: datetime


class ProblemAttemptCreate(BaseModel):
    problem_id: UUID
    platform_account_id: UUID | None = None
    is_solved: bool
    attempts_count: int = Field(default=1, ge=1)
    time_taken_minutes: int | None = Field(default=None, ge=1)
    notes: str | None = None


class ProblemAttemptUpdate(BaseModel):
    is_solved: bool | None = None
    attempts_count: int | None = Field(default=None, ge=1)
    time_taken_minutes: int | None = Field(default=None, ge=1)
    notes: str | None = None


class ProblemAttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    problem_id: UUID
    platform_account_id: UUID | None
    is_solved: bool
    attempts_count: int
    time_taken_minutes: int | None
    attempted_at: datetime
    notes: str | None


class ProblemSubmissionCreate(BaseModel):
    submission_number: int = Field(ge=1)
    is_accepted: bool
    submitted_at: datetime | None = None


class ProblemSubmissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    problem_attempt_id: UUID
    submission_number: int
    is_accepted: bool
    submitted_at: datetime


class TopicMasteryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    topic_id: UUID

    mastery_score: float
    mastery_level: str

    problems_attempted: int
    problems_solved: int
    accuracy_percentage: float

    difficulty_score: float
    first_attempt_success_percentage: float | None
    submission_history_problems: int
    coverage_percentage: float
    consistency_score: float
    recency_score: float

    last_practiced_at: datetime | None
    updated_at: datetime
