
from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from recommender.database.base import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PlatformProfileSnapshot(Base):
    """
    Stores profile statistics fetched from external coding platforms.

    Separate from PlatformStatistic, which is used by LeetCode.
    """

    __tablename__ = "platform_profile_snapshots"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    platform_account_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("platform_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    total_solved: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    submissions_scanned: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    accepted_submissions: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    current_rating: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    max_rating: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    current_rank: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    max_rank: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    contest_count: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    metrics: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
