"""add password setup tokens

Revision ID: e8c41f7a9b20
Revises: d4f7a91c2e60
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "e8c41f7a9b20"
down_revision: Union[str, Sequence[str], None] = "d4f7a91c2e60"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "password_setup_tokens",
        sa.Column(
            "token_id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.user_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "token_hash",
            sa.String(64),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column(
            "consumed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "revoked_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    op.create_index(
        "ix_password_setup_tokens_user_id",
        "password_setup_tokens",
        ["user_id"],
    )

    op.create_index(
        "ix_password_setup_tokens_expires_at",
        "password_setup_tokens",
        ["expires_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_password_setup_tokens_expires_at",
        table_name="password_setup_tokens",
    )
    op.drop_index(
        "ix_password_setup_tokens_user_id",
        table_name="password_setup_tokens",
    )
    op.drop_table("password_setup_tokens")
