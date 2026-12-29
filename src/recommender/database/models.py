
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from recommender.database.base import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    # Administrator privileges are disabled by default.
    is_admin: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    platform_accounts: Mapped[list["PlatformAccount"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )

    preferences: Mapped["UserPreference | None"] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )

    problem_attempts: Mapped[list["ProblemAttempt"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )

    problem_submissions: Mapped[list["ProblemSubmission"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )

    topic_masteries: Mapped[list["TopicMastery"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class PlatformAccount(Base):
    __tablename__ = "platform_accounts"

    __table_args__ = (
        Index(
            "uq_platform_normalized_username",
            text("LOWER(TRIM(platform))"),
            text("LOWER(TRIM(platform_username))"),
            unique=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    platform: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    platform_username: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    external_user_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    profile_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    verification_token_hash: Mapped[str | None] = mapped_column(
        String(64), nullable=True,
    )
    verification_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    verification_attempts: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
    )
    verification_last_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    user: Mapped["User"] = relationship(
        back_populates="platform_accounts",
    )

    statistics: Mapped[list["PlatformStatistic"]] = relationship(
        back_populates="platform_account",
        cascade="all, delete-orphan",
        order_by="PlatformStatistic.fetched_at.desc()",
    )


class PlatformStatistic(Base):
    __tablename__ = "platform_statistics"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    platform_account_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("platform_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    total_solved: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    easy_solved: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    medium_solved: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    hard_solved: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    total_questions: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    global_ranking: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    contest_rating: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    platform_account: Mapped["PlatformAccount"] = relationship(
        back_populates="statistics",
    )


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    daily_goal_minutes: Mapped[int] = mapped_column(
        Integer,
        default=60,
        nullable=False,
    )

    preferred_language: Mapped[str] = mapped_column(
        String(50),
        default="Python",
        nullable=False,
    )

    user: Mapped["User"] = relationship(
        back_populates="preferences",
    )


class Topic(Base):
    __tablename__ = "topics"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    problem_topics: Mapped[list["ProblemTopic"]] = relationship(
        back_populates="topic",
        cascade="all, delete-orphan",
    )

    masteries: Mapped[list["TopicMastery"]] = relationship(
        back_populates="topic",
        cascade="all, delete-orphan",
    )


class CodingProblem(Base):
    __tablename__ = "coding_problems"

    __table_args__ = (
        UniqueConstraint(
            "platform",
            "external_problem_id",
            name="uq_platform_external_problem",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    platform: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    external_problem_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    problem_url: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    difficulty: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    problem_topics: Mapped[list["ProblemTopic"]] = relationship(
        back_populates="problem",
        cascade="all, delete-orphan",
    )

    attempts: Mapped[list["ProblemAttempt"]] = relationship(
        back_populates="problem",
        cascade="all, delete-orphan",
    )


class ProblemTopic(Base):
    __tablename__ = "problem_topics"

    __table_args__ = (
        UniqueConstraint(
            "problem_id",
            "topic_id",
            name="uq_problem_topic",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    topic_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    problem: Mapped["CodingProblem"] = relationship(
        back_populates="problem_topics",
    )

    topic: Mapped["Topic"] = relationship(
        back_populates="problem_topics",
    )


class ProblemAttempt(Base):
    __tablename__ = "problem_attempts"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("coding_problems.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    platform_account_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("platform_accounts.id", ondelete="SET NULL"),
        nullable=True,
    )

    is_solved: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    attempts_count: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False,
    )

    time_taken_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    attempted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    user: Mapped["User"] = relationship(
        back_populates="problem_attempts",
    )

    problem: Mapped["CodingProblem"] = relationship(
        back_populates="attempts",
    )

    submissions: Mapped[list["ProblemSubmission"]] = relationship(
        back_populates="problem_attempt",
        cascade="all, delete-orphan",
        order_by="ProblemSubmission.submission_number",
    )


class ProblemSubmission(Base):
    __tablename__ = "problem_submissions"

    __table_args__ = (
        UniqueConstraint(
            "problem_attempt_id",
            "submission_number",
            name="uq_attempt_submission_number",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    problem_attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("problem_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    submission_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    is_accepted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True,
    )

    user: Mapped["User"] = relationship(
        back_populates="problem_submissions",
    )

    problem_attempt: Mapped["ProblemAttempt"] = relationship(
        back_populates="submissions",
    )



class AIPersonalModel(Base):
    """Versioned, JSON-serializable model artifact scoped to one APR user."""

    __tablename__ = "ai_personal_models"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )

    algorithm: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
    )

    artifact_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    feature_schema_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    training_fingerprint: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    training_records: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    artifact: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )

    metrics: Mapped[dict] = mapped_column(
        __import__("sqlalchemy").JSON,
        nullable=False,
        default=dict,
    )

    trained_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )


class TopicMastery(Base):
    __tablename__ = "topic_mastery"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "topic_id",
            name="uq_user_topic_mastery",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    topic_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    mastery_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    problems_attempted: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    problems_solved: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    accuracy_percentage: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    last_practiced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    user: Mapped["User"] = relationship(
        back_populates="topic_masteries",
    )

    topic: Mapped["Topic"] = relationship(
        back_populates="masteries",
    )
