from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import get_settings
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.connection import alembic_config_url, normalize_database_url, psycopg_connect_args

config = context.config
database_url_value = config.attributes.get("database_url") or get_settings().database_url
if not database_url_value:
    raise RuntimeError("DATABASE_URL debe configurarse para administrar migraciones")
database_url = normalize_database_url(database_url_value)
config.set_main_option("sqlalchemy.url", alembic_config_url(database_url))
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    provided_connection = config.attributes.get("connection")
    if provided_connection is not None:
        context.configure(
            connection=provided_connection, target_metadata=target_metadata, compare_type=True
        )
        with context.begin_transaction():
            context.run_migrations()
        return
    connectable = create_engine(
        database_url,
        poolclass=pool.NullPool,
        hide_parameters=True,
        connect_args=psycopg_connect_args(database_url),
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
