"""add emergency admin recovery

Revision ID: 9594f47700f0
Revises: 8c5d4e2b4109
Create Date: 2026-12-25 20:56:04.275411

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9594f47700f0'
down_revision: Union[str, Sequence[str], None] = '8c5d4e2b4109'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        'emergency_recovery_credentials',
        sa.Column('credential_id', sa.Integer(), nullable=False),
        sa.Column('code_hash', sa.String(length=64), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('consumed_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            'credential_id = 1',
            name='ck_emergency_recovery_singleton',
        ),
        sa.PrimaryKeyConstraint('credential_id'),
    )

    op.create_table(
        'security_audit_events',
        sa.Column('event_id', sa.UUID(), nullable=False),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('outcome', sa.String(length=30), nullable=False),
        sa.Column('target_user_id', sa.UUID(), nullable=True),
        sa.Column('client_ip', sa.String(length=45), nullable=True),
        sa.Column(
            'details',
            sa.JSON(),
            server_default='{}',
            nullable=False,
        ),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ['target_user_id'],
            ['users.user_id'],
            ondelete='SET NULL',
        ),
        sa.PrimaryKeyConstraint('event_id'),
    )

    op.create_index(
        op.f('ix_security_audit_events_created_at'),
        'security_audit_events',
        ['created_at'],
        unique=False,
    )

    op.create_index(
        op.f('ix_security_audit_events_event_type'),
        'security_audit_events',
        ['event_type'],
        unique=False,
    )

    op.create_index(
        op.f('ix_security_audit_events_target_user_id'),
        'security_audit_events',
        ['target_user_id'],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_index(
        op.f('ix_security_audit_events_target_user_id'),
        table_name='security_audit_events',
    )

    op.drop_index(
        op.f('ix_security_audit_events_event_type'),
        table_name='security_audit_events',
    )

    op.drop_index(
        op.f('ix_security_audit_events_created_at'),
        table_name='security_audit_events',
    )

    op.drop_table('security_audit_events')
    op.drop_table('emergency_recovery_credentials')