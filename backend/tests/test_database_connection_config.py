from configparser import ConfigParser

import pytest
from sqlalchemy.engine import make_url
from sqlalchemy.pool import QueuePool

from app.core.config import Settings
from app.db.connection import (
    alembic_config_url,
    is_supabase_pooler,
    is_supabase_transaction_pooler,
    normalize_database_url,
    psycopg_connect_args,
    runtime_engine_options,
)


def test_production_accepts_postgres_scheme_and_normalizes_to_psycopg() -> None:
    settings = Settings(
        _env_file=None,
        app_environment="production",
        database_url="postgres://postgres:sample-password@db.example.test:5432/postgres",
        jwt_secret_key="test-only-secret-with-more-than-32-characters",
        cors_origins=["https://web.example.test"],
    )

    url = normalize_database_url(settings.database_url)

    assert url.drivername == "postgresql+psycopg"


def test_production_rejects_non_psycopg_postgresql_driver() -> None:
    with pytest.raises(ValueError, match="PostgreSQL con Psycopg 3"):
        Settings(
            _env_file=None,
            app_environment="production",
            database_url="postgresql+psycopg2://postgres:password@db.example.test:5432/postgres",
            jwt_secret_key="test-only-secret-with-more-than-32-characters",
            cors_origins=["https://web.example.test"],
        )


def test_alembic_url_keeps_encoded_password_and_driver() -> None:
    url = normalize_database_url(
        "postgresql://postgres:sample%40password%25value@db.example.test:5432/postgres"
    )

    assert url.drivername == "postgresql+psycopg"
    assert url.password == "sample@password%value"
    assert "***" in str(url)
    assert (
        alembic_config_url(url)
        == "postgresql+psycopg://postgres:sample%%40password%%25value@db.example.test:5432/postgres"
    )
    parser = ConfigParser()
    parser.add_section("alembic")
    parser.set("alembic", "sqlalchemy.url", alembic_config_url(url))
    assert parser.get("alembic", "sqlalchemy.url") == url.render_as_string(hide_password=False)


def test_transaction_pooler_disables_prepared_statements_and_bounds_client_pool() -> None:
    transaction_url = make_url(
        "postgresql://postgres.project-ref:password@aws-0-us-west-2.pooler.supabase.com:6543/postgres"
    )
    session_url = make_url(
        "postgresql://postgres.project-ref:password@aws-0-us-west-2.pooler.supabase.com:5432/postgres"
    )

    assert is_supabase_transaction_pooler(transaction_url)
    assert psycopg_connect_args(transaction_url) == {
        "prepare_threshold": None,
        "connect_timeout": 10,
        "sslmode": "require",
    }
    options = runtime_engine_options(transaction_url)
    assert options["poolclass"] is QueuePool
    assert options["pool_size"] == 2
    assert options["max_overflow"] == 2
    assert options["pool_pre_ping"] is True
    assert options["pool_use_lifo"] is True
    assert options["connect_args"] == {
        "prepare_threshold": None,
        "connect_timeout": 10,
        "sslmode": "require",
    }
    assert not is_supabase_transaction_pooler(session_url)
    assert is_supabase_pooler(session_url)
    assert psycopg_connect_args(session_url) == {"connect_timeout": 10, "sslmode": "require"}
    assert runtime_engine_options(session_url)["poolclass"] is QueuePool
    assert runtime_engine_options(session_url)["pool_size"] == 2
