
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class LearningPathProblem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    problem_id: UUID
    platform: str
    external_problem_id: str
    title: str
    problem_url: str | None
    difficulty: str
    recommendation_reason: str
    is_attempted: bool = False
    is_completed: bool = False
    is_preview: bool = False


class LearningPathTopic(BaseModel):
    topic_id: UUID
    topic_name: str
    mastery_score: float
    accuracy_percentage: float
    priority: str
    recommended_difficulty: str
    prerequisites: list[str]
    is_unlocked: bool
    recommendation_reason: str
    problems: list[LearningPathProblem]

    stage_number: int = 1
    stage_total_problems: int = 0
    stage_completed_problems: int = 0
    stage_progress_percentage: float = 0.0

    is_stage_completed: bool = False
    is_topic_completed: bool = False

    total_topic_problems: int = 0
    total_completed_problems: int = 0
    overall_progress_percentage: float = 0.0

    total_recommended_problems: int = 0
    completed_problems: int = 0
    progress_percentage: float = 0.0


class LearningPathResponse(BaseModel):
    total_topics: int
    completed_topics: int
    pending_topics: int
    learning_path: list[LearningPathTopic]
    message: str
