"""Add Google identities linked to APR users.

Revision ID: b9e1f2a4c6d8
Revises: a4b7c9d2e610
"""

from alembic import op
import sqlalchemy as sa


revision = "b9e1f2a4c6d8"
down_revision = "a4b7c9d2e610"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_google_identities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("google_sub", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "google_sub",
            name="uq_user_google_identities_google_sub",
        ),
        sa.UniqueConstraint(
            "user_id",
            name="uq_user_google_identities_user_id",
        ),
    )


def downgrade() -> None:
    op.drop_table("user_google_identities")
