"""separate SSO access from SSO requirement

Revision ID: d4f7a91c2e60
Revises: b7cac6407da0
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4f7a91c2e60"
down_revision: Union[str, Sequence[str], None] = "b7cac6407da0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Preserve the existing SSO policy for every account.
    op.add_column(
        "users",
        sa.Column(
            "sso_access_allowed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )

    op.add_column(
        "users",
        sa.Column(
            "sso_required",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )

    # Existing SSO-enabled accounts retain mandatory SSO.
    # Existing password accounts retain password-only access.
    op.execute("""
        UPDATE users
        SET
            sso_access_allowed = sso_enabled,
            sso_required = sso_enabled
    """)

    op.drop_column("users", "sso_enabled")


def downgrade() -> None:
    # The legacy model cannot represent optional SSO access.
    # Map the old setting to the new mandatory-SSO setting.
    op.add_column(
        "users",
        sa.Column(
            "sso_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )

    op.execute("""
        UPDATE users
        SET sso_enabled = sso_required
    """)

    op.drop_column("users", "sso_required")
    op.drop_column("users", "sso_access_allowed")
