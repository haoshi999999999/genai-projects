"""add sso transaction purpose and user

Revision ID: f144779d8710
Revises: c8430f5a91d2
Create Date: 2026-12-21 21:34:45.332485

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f144779d8710"
down_revision: Union[str, Sequence[str], None] = "c8430f5a91d2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        "sso_transactions",
        sa.Column(
            "purpose",
            sa.String(length=20),
            server_default="login",
            nullable=False,
        ),
    )

    op.add_column(
        "sso_transactions",
        sa.Column(
            "user_id",
            sa.UUID(),
            nullable=True,
        ),
    )

    op.create_index(
        "ix_sso_transactions_user_id",
        "sso_transactions",
        ["user_id"],
        unique=False,
    )

    op.create_foreign_key(
        "fk_sso_transactions_user_id_users",
        "sso_transactions",
        "users",
        ["user_id"],
        ["user_id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_constraint(
        "fk_sso_transactions_user_id_users",
        "sso_transactions",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_sso_transactions_user_id",
        table_name="sso_transactions",
    )

    op.drop_column("sso_transactions", "user_id")
    op.drop_column("sso_transactions", "purpose")