"""Initial migration for Vita Intelligence.

Creación de tablas base: configuración, auditoría y metadatos.

Estas tablas son transversales y compartidas por todos los módulos.
Ninguna tabla de datos comerciales (ventas, productos, etc.) se incluye
en esta migración base; esas tablas serán creadas por los módulos
correspondientes (inventory, finance, etc.) en migraciones posteriores.
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "base"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Tabla de configuración general del sistema
    op.create_table(
        "system_config",
        sa.Column("key", sa.String(255), primary_key=True),
        sa.Column("value", sa.Text, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Tabla de auditoría básica (quién hizo qué y cuándo)
    op.create_table(
        "audit_log",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("action", sa.String(120), nullable=False),
        sa.Column("entity_type", sa.String(80), nullable=False),
        sa.Column("entity_id", sa.String(80), nullable=False),
        sa.Column("performed_by", sa.String(80), nullable=True),
        sa.Column("performed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("details", sa.JSON, nullable=True),
    )

    # Tabla de proveedores de IA registrados
    op.create_table(
        "ai_provider_registry",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("provider_name", sa.String(120), nullable=False, unique=True),
        sa.Column("model_name", sa.String(120), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, default="active"),
        sa.Column("endpoint_url", sa.Text, nullable=True),
        sa.Column("last_health_check", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ai_provider_registry")
    op.drop_table("audit_log")
    op.drop_table("system_config")