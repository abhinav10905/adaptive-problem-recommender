"""Add secure platform ownership verification challenge state.

Revision ID: a4b7c9d2e610
Revises: 9c4d2f7a1b60
"""

from alembic import op
import sqlalchemy as sa


revision = "a4b7c9d2e610"
down_revision = "9c4d2f7a1b60"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "platform_accounts",
        sa.Column("verification_token_hash", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "platform_accounts",
        sa.Column("verification_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "platform_accounts",
        sa.Column(
            "verification_attempts",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )
    op.add_column(
        "platform_accounts",
        sa.Column("verification_last_requested_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("platform_accounts", "verification_last_requested_at")
    op.drop_column("platform_accounts", "verification_attempts")
    op.drop_column("platform_accounts", "verification_expires_at")
    op.drop_column("platform_accounts", "verification_token_hash")
