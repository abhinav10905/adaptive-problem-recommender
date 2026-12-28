
"""Enforce globally unique normalized platform handles.

Revision ID: 9c4d2f7a1b60
Revises: f3a2c91d7b40
"""

from alembic import op


revision = "9c4d2f7a1b60"
down_revision = "f3a2c91d7b40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Remove the previous per-user uniqueness rule.
    op.drop_constraint(
        "uq_user_platform_username",
        "platform_accounts",
        type_="unique",
    )

    # Prevent the same platform handle from being claimed by
    # multiple application users, including case/space variants.
    op.execute(
        """
        CREATE UNIQUE INDEX uq_platform_normalized_username
        ON platform_accounts (
            LOWER(TRIM(platform)),
            LOWER(TRIM(platform_username))
        )
        """
    )

    # Public profile retrieval is not proof of ownership.
    # Existing flags were set by profile synchronization and
    # cannot be treated as verified ownership.
    op.execute(
        """
        UPDATE platform_accounts
        SET is_verified = FALSE
        WHERE is_verified IS TRUE
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP INDEX IF EXISTS uq_platform_normalized_username
        """
    )

    op.create_unique_constraint(
        "uq_user_platform_username",
        "platform_accounts",
        [
            "user_id",
            "platform",
            "platform_username",
        ],
    )
