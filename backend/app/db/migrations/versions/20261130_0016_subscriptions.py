"""Planes versionados, suscripciones y periodos administrativos."""

import sqlalchemy as sa
from alembic import op

revision = "20261130_0016"
down_revision = "20261130_0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "plans",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("code", sa.String(60), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.String(255)),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("code", name="uq_plans_code"),
        sa.CheckConstraint("status IN ('active', 'inactive')", name="valid_status"),
    )
    op.create_table(
        "plan_versions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "plan_id",
            sa.Uuid(),
            sa.ForeignKey("plans.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("price_monthly", sa.Numeric(12, 2), nullable=False),
        sa.Column("billing_months", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("max_users", sa.Integer()),
        sa.Column("max_branches", sa.Integer()),
        sa.Column("max_products", sa.Integer()),
        sa.Column("features", sa.JSON(), nullable=False),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("plan_id", "version", name="uq_plan_versions_plan_version"),
        sa.UniqueConstraint("id", "plan_id", name="uq_plan_versions_id_plan"),
        sa.CheckConstraint("version >= 1", name="valid_version"),
        sa.CheckConstraint("price_monthly >= 0", name="valid_price"),
        sa.CheckConstraint("billing_months BETWEEN 1 AND 12", name="valid_billing_months"),
        sa.CheckConstraint("max_users IS NULL OR max_users >= 1", name="valid_max_users"),
        sa.CheckConstraint("max_branches IS NULL OR max_branches >= 1", name="valid_max_branches"),
        sa.CheckConstraint("max_products IS NULL OR max_products >= 1", name="valid_max_products"),
    )
    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "company_id",
            sa.Uuid(),
            sa.ForeignKey("companies.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "plan_version_id",
            sa.Uuid(),
            sa.ForeignKey("plan_versions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("auto_renew", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("cancel_at_period_end", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("canceled_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("company_id", name="uq_subscriptions_company"),
        sa.CheckConstraint(
            "status IN ('active', 'trial', 'past_due', 'canceled', 'expired')",
            name="valid_status",
        ),
        sa.CheckConstraint("ends_on >= starts_on", name="valid_dates"),
    )
    op.create_index("ix_subscriptions_status_end", "subscriptions", ["status", "ends_on"])
    op.create_table(
        "subscription_periods",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "subscription_id",
            sa.Uuid(),
            sa.ForeignKey("subscriptions.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="USD"),
        sa.Column("status", sa.String(20), nullable=False, server_default="current"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("subscription_id", "starts_on", name="uq_subscription_periods_start"),
        sa.CheckConstraint("ends_on >= starts_on", name="valid_dates"),
        sa.CheckConstraint("status IN ('current', 'closed', 'canceled')", name="valid_status"),
        sa.CheckConstraint("amount >= 0", name="valid_amount"),
    )
    op.create_index(
        "ix_subscription_periods_subscription",
        "subscription_periods",
        ["subscription_id", "starts_on"],
    )


def downgrade() -> None:
    raise RuntimeError(
        "Conservar planes, suscripciones y periodos; restaurar un respaldo revisado."
    )
