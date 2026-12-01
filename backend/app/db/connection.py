from typing import Any

from sqlalchemy.engine import URL, make_url
from sqlalchemy.pool import NullPool


def normalize_database_url(value: str) -> URL:
    """Use Psycopg 3 explicitly for PostgreSQL URLs."""
    url = make_url(value)
    if url.drivername in {"postgres", "postgresql"}:
        return url.set(drivername="postgresql+psycopg")
    return url


def is_supabase_transaction_pooler(url: URL) -> bool:
    return url.host is not None and url.host.endswith(".pooler.supabase.com") and url.port == 6543


def psycopg_connect_args(url: URL) -> dict[str, Any]:
    """Disable Psycopg prepared statements for Supabase's shared transaction pooler."""
    args: dict[str, Any] = {}
    if url.drivername.startswith(("postgres", "postgresql")):
        args["connect_timeout"] = 10
        if url.host and url.host.endswith((".supabase.com", ".supabase.co")):
            args["sslmode"] = "require"
    if is_supabase_transaction_pooler(url):
        args["prepare_threshold"] = None
    return args


def runtime_engine_options(url: URL) -> dict[str, Any]:
    options: dict[str, Any] = {"pool_pre_ping": True, "hide_parameters": True}
    options["connect_args"] = psycopg_connect_args(url)
    if is_supabase_transaction_pooler(url):
        options["poolclass"] = NullPool
        options["connect_args"] = psycopg_connect_args(url)
    return options


def alembic_config_url(url: URL) -> str:
    """Render the URL with its password for Alembic's in-memory configuration only."""
    return url.render_as_string(hide_password=False).replace("%", "%%")
