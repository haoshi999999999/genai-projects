"""make SSO mandatory per user

Revision ID: b7cac6407da0
Revises: c8610253a230
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b7cac6407da0'
down_revision: Union[str, Sequence[str], None] = 'c8610253a230'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    # New accounts use password authentication by default.
    op.alter_column(
        'users',
        'sso_enabled',
        existing_type=sa.Boolean(),
        existing_nullable=False,
        server_default=sa.text('false'),
    )

    # Accounts with linked OIDC identities require SSO.
    # All accounts without linked identities use password login.
    op.execute("""
        UPDATE users
        SET sso_enabled = EXISTS (
            SELECT 1
            FROM external_identities
            WHERE external_identities.user_id = users.user_id
        )
    """)


def downgrade() -> None:

    # Restore the original database default.
    # Preserve individual account settings.
    op.alter_column(
        'users',
        'sso_enabled',
        existing_type=sa.Boolean(),
        existing_nullable=False,
        server_default=sa.text('true'),
    )
