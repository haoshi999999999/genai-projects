"""introduce uuid identities and roles

Revision ID: a8d9afd8eb3a
Revises: 746ddf538f1e
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "a8d9afd8eb3a"
down_revision: Union[str, Sequence[str], None] = "746ddf538f1e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create roles table and seed initial roles.
    op.create_table(
        "roles",
        sa.Column("role_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint("role_id"),
        sa.UniqueConstraint("name"),
    )

    roles_table = sa.table(
        "roles",
        sa.column("role_id", sa.Integer()),
        sa.column("name", sa.String()),
    )

    op.bulk_insert(
        roles_table,
        [
            {"role_id": 1, "name": "user"},
            {"role_id": 2, "name": "admin"},
        ],
    )

    # Synchronize the auto-increment sequence after explicit IDs.
    op.execute(
        """
        SELECT setval(
            pg_get_serial_sequence('roles', 'role_id'),
            (SELECT MAX(role_id) FROM roles)
        )
        """
    )

    # 2. Add UUID identity and role reference to users.
    op.add_column(
        "users",
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )

    op.add_column(
        "users",
        sa.Column("role_id", sa.Integer(), nullable=True),
    )

    # Generate UUIDs for all existing users.
    op.execute(
        sa.text(
            "UPDATE users SET user_id = gen_random_uuid() "
            "WHERE user_id IS NULL"
        )
    )

    # Assign existing users the default user role.
    op.execute(
        sa.text(
            "UPDATE users SET role_id = 1 WHERE role_id IS NULL"
        )
    )

    op.alter_column(
        "users",
        "user_id",
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=False,
    )

    op.alter_column(
        "users",
        "role_id",
        existing_type=sa.Integer(),
        nullable=False,
    )

    op.create_foreign_key(
        "users_role_id_fkey",
        "users",
        "roles",
        ["role_id"],
        ["role_id"],
    )

    # 3. Change users primary key from email to user_id.
    # Keep email unique because existing sessions still reference it.
    op.drop_constraint(
        "sessions_user_email_fkey",
        "sessions",
        type_="foreignkey",
    )

    op.drop_constraint(
        "users_pkey",
        "users",
        type_="primary",
    )

    op.create_unique_constraint(
        "users_email_key",
        "users",
        ["email"],
    )

    op.create_primary_key(
        "users_pkey",
        "users",
        ["user_id"],
    )

    # Restore the legacy email-based session relationship.
    op.create_foreign_key(
        "sessions_user_email_fkey",
        "sessions",
        "users",
        ["user_email"],
        ["email"],
    )

    # 4. Add UUID ownership to sessions.
    op.add_column(
        "sessions",
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )

    # Backfill UUID ownership using the existing email relationship.
    op.execute(
        sa.text(
            """
            UPDATE sessions
            SET user_id = users.user_id
            FROM users
            WHERE sessions.user_email = users.email
            """
        )
    )

    op.alter_column(
        "sessions",
        "user_id",
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=False,
    )

    op.create_foreign_key(
        "sessions_user_id_fkey",
        "sessions",
        "users",
        ["user_id"],
        ["user_id"],
    )


def downgrade() -> None:
    # 1. Remove UUID session ownership.
    op.drop_constraint(
        "sessions_user_id_fkey",
        "sessions",
        type_="foreignkey",
    )

    op.drop_column("sessions", "user_id")

    # 2. Restore email as the users primary key.
    op.drop_constraint(
        "sessions_user_email_fkey",
        "sessions",
        type_="foreignkey",
    )

    op.drop_constraint(
        "users_pkey",
        "users",
        type_="primary",
    )

    op.drop_constraint(
        "users_email_key",
        "users",
        type_="unique",
    )

    op.create_primary_key(
        "users_pkey",
        "users",
        ["email"],
    )

    op.create_foreign_key(
        "sessions_user_email_fkey",
        "sessions",
        "users",
        ["user_email"],
        ["email"],
    )

    # 3. Remove role assignment and UUID identity.
    op.drop_constraint(
        "users_role_id_fkey",
        "users",
        type_="foreignkey",
    )

    op.drop_column("users", "role_id")
    op.drop_column("users", "user_id")

    # 4. Remove roles table.
    op.drop_table("roles")