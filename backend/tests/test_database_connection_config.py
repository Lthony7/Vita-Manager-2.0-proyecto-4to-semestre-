from configparser import ConfigParser

from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

from app.db.connection import (
    alembic_config_url,
    is_supabase_transaction_pooler,
    normalize_database_url,
    psycopg_connect_args,
    runtime_engine_options,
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


def test_transaction_pooler_disables_prepared_statements_and_client_pool() -> None:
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
    assert runtime_engine_options(transaction_url)["poolclass"] is NullPool
    assert runtime_engine_options(transaction_url)["connect_args"] == {
        "prepare_threshold": None,
        "connect_timeout": 10,
        "sslmode": "require",
    }
    assert not is_supabase_transaction_pooler(session_url)
    assert psycopg_connect_args(session_url) == {"connect_timeout": 10, "sslmode": "require"}
    assert "poolclass" not in runtime_engine_options(session_url)
