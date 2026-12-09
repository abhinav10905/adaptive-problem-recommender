
"""initial database schema

Revision ID: d6c724cdc6eb
Revises:
Create Date: 2026-12-08 21:40:14.951259
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d6c724cdc6eb"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        "users",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=True
        )
    )

    op.execute(
        "UPDATE users SET updated_at = CURRENT_TIMESTAMP "
        "WHERE updated_at IS NULL"
    )

    op.alter_column(
        "users",
        "updated_at",
        existing_type=sa.DateTime(timezone=True),
        nullable=False
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_column("users", "updated_at")
