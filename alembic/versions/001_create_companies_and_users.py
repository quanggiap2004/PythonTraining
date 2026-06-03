"""create companies and users tables

Revision ID: 001
Revises:
Create Date: 2026-06-03

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    subscription_tier_enum = postgresql.ENUM(
        "basic", "premium", "enterprise", name="subscriptiontier", create_type=True
    )
    subscription_tier_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "companies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column(
            "subscription_tier",
            sa.Enum("basic", "premium", "enterprise", name="subscriptiontier", create_constraint=False),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )

    op.execute(
        "CREATE UNIQUE INDEX uq_companies_name_lower ON companies (lower(name))"
    )

    role_enum = postgresql.ENUM(
        "corporate_admin", "member", "platform_admin", name="role", create_type=True
    )
    role_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "company_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("companies.id"),
            nullable=False,
        ),
        sa.Column("email", sa.String(320), unique=True, nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("corporate_admin", "member", "platform_admin", name="role", create_constraint=False),
            nullable=False,
            server_default="corporate_admin",
        ),
        sa.Column("is_temp_password", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )


def downgrade() -> None:
    op.drop_table("users")
    op.drop_table("companies")

    op.execute("DROP TYPE IF EXISTS role")
    op.execute("DROP TYPE IF EXISTS subscriptiontier")
