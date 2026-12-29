"""Add durable per-user AI model artifacts.

Revision ID: c7e4a91d2f60
Revises: b9e1f2a4c6d8
"""

from alembic import op
import sqlalchemy as sa


revision = "c7e4a91d2f60"
down_revision = "b9e1f2a4c6d8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_personal_models",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("algorithm", sa.String(length=80), nullable=False),
        sa.Column("artifact_version", sa.Integer(), nullable=False),
        sa.Column("feature_schema_version", sa.Integer(), nullable=False),
        sa.Column("training_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("training_records", sa.Integer(), nullable=False),
        sa.Column("artifact", sa.JSON(), nullable=False),
        sa.Column("metrics", sa.JSON(), nullable=False),
        sa.Column("trained_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_ai_personal_models_user_id"),
    )
    op.create_index(
        op.f("ix_ai_personal_models_user_id"),
        "ai_personal_models",
        ["user_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_ai_personal_models_user_id"),
        table_name="ai_personal_models",
    )
    op.drop_table("ai_personal_models")
