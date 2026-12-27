
"""Add platform profile snapshots.

Revision ID: f3a2c91d7b40
Revises: e82a91b4c6d3
"""

from alembic import op
import sqlalchemy as sa


revision = "f3a2c91d7b40"
down_revision = "e82a91b4c6d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "platform_profile_snapshots",
        sa.Column(
            "id",
            sa.Uuid(),
            nullable=False,
        ),
        sa.Column(
            "platform_account_id",
            sa.Uuid(),
            nullable=False,
        ),
        sa.Column(
            "total_solved",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "submissions_scanned",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "accepted_submissions",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "current_rating",
            sa.Float(),
            nullable=True,
        ),
        sa.Column(
            "max_rating",
            sa.Float(),
            nullable=True,
        ),
        sa.Column(
            "current_rank",
            sa.String(length=100),
            nullable=True,
        ),
        sa.Column(
            "max_rank",
            sa.String(length=100),
            nullable=True,
        ),
        sa.Column(
            "contest_count",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "metrics",
            sa.JSON(),
            nullable=False,
        ),
        sa.Column(
            "fetched_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["platform_account_id"],
            ["platform_accounts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        op.f("ix_platform_profile_snapshots_platform_account_id"),
        "platform_profile_snapshots",
        ["platform_account_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_platform_profile_snapshots_platform_account_id"),
        table_name="platform_profile_snapshots",
    )

    op.drop_table("platform_profile_snapshots")
