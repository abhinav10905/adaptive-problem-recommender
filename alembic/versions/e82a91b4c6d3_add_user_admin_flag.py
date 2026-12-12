
"""add user admin flag

Revision ID: e82a91b4c6d3
Revises: d0f3c221cabc
"""

from alembic import op
import sqlalchemy as sa


revision = "e82a91b4c6d3"
down_revision = "d0f3c221cabc"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_admin",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "is_admin")
