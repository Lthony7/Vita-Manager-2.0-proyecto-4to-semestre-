"""Acceso global explícito y auditoría independiente del comercio."""

import sqlalchemy as sa
from alembic import op

revision = "20261130_0015"
down_revision = "20261130_0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "platform_access",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("role", sa.String(24), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("token_version", sa.Integer(), nullable=False),
        sa.Column("failed_attempts", sa.Integer(), nullable=False),
        sa.Column("blocked_until", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("role IN ('administrator', 'auditor')", name="valid_role"),
        sa.CheckConstraint("token_version >= 1", name="valid_token_version"),
        sa.CheckConstraint("failed_attempts >= 0", name="valid_failed_attempts"),
    )
    op.create_table(
        "platform_audit_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("actor_user_id", sa.Uuid(), sa.ForeignKey("users.id")),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("action", sa.String(50), nullable=False),
        sa.Column("entity_type", sa.String(40), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(240), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("source IN ('api', 'operator_cli')", name="valid_source"),
    )
    op.create_index("ix_platform_audit_created", "platform_audit_events", ["created_at", "id"])


def downgrade() -> None:
    raise RuntimeError(
        "Conservar el historial de accesos globales; restaurar un respaldo revisado."
    )
