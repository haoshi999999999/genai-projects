from alembic import op
import sqlalchemy as sa


revision = "8c5d4e2b4109"
down_revision = "f144779d8710"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "password_setup_tokens",
        sa.Column(
            "purpose",
            sa.String(length=20),
            nullable=False,
            server_default="setup",
        ),
    )


def downgrade():
    op.drop_column(
        "password_setup_tokens",
        "purpose",
    )