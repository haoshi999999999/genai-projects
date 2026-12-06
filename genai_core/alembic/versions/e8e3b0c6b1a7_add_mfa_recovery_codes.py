"""add MFA recovery codes

Revision ID: e8e3b0c6b1a7
Revises: 8d348b34c991
Create Date: 2026-12-03 22:08:15.564093

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e8e3b0c6b1a7'
down_revision: Union[str, Sequence[str], None] = '8d348b34c991'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        'user_mfa_recovery_codes',
        sa.Column('recovery_code_id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('code_hash', sa.String(length=255), nullable=False),
        sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ['user_id'],
            ['users.user_id'],
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('recovery_code_id'),
    )

    op.create_index(
        "ix_user_mfa_recovery_codes_user_id",
        "user_mfa_recovery_codes",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_index(
        "ix_user_mfa_recovery_codes_user_id",
        table_name="user_mfa_recovery_codes",
    )

    op.drop_table('user_mfa_recovery_codes')
