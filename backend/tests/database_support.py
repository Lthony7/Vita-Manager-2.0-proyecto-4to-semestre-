import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection
from sqlalchemy.engine import URL

from app.db.connection import normalize_database_url


def test_database_url() -> URL | None:
    value = os.getenv("TEST_DATABASE_URL")
    if not value:
        return None
    url = normalize_database_url(value)
    if (
        url.drivername != "postgresql+psycopg"
        or url.host not in {"127.0.0.1", "localhost"}
        or not (url.database or "").startswith("traceflow_test")
    ):
        raise RuntimeError(
            "TEST_DATABASE_URL debe ser PostgreSQL local y usar una base traceflow_test*"
        )
    return url


def migrate(connection: Connection) -> None:
    config = Config()
    config.set_main_option(
        "script_location", str(Path(__file__).resolve().parents[1] / "app/db/migrations")
    )
    config.attributes["connection"] = connection
    # An injected connection is mandatory: this URL is only used for dialect configuration.
    config.attributes["database_url"] = connection.engine.url.render_as_string(hide_password=False)
    command.upgrade(config, "head")
