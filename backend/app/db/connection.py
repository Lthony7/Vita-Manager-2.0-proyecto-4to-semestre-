from typing import Any

from sqlalchemy.engine import URL, make_url
from sqlalchemy.pool import QueuePool


def normalize_database_url(value: str) -> URL:
    """Use Psycopg 3 explicitly for PostgreSQL URLs."""
    url = make_url(value)
    if url.drivername in {"postgres", "postgresql"}:
        return url.set(drivername="postgresql+psycopg")
    return url


def is_supabase_pooler(url: URL) -> bool:
    return (
        url.host is not None
        and url.host.endswith(".pooler.supabase.com")
        and url.port in {5432, 6543}
    )


def is_supabase_transaction_pooler(url: URL) -> bool:
    return is_supabase_pooler(url) and url.port == 6543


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
    options: dict[str, Any] = {
        "pool_pre_ping": True,
        "hide_parameters": True,
        "connect_args": psycopg_connect_args(url),
    }
    if is_supabase_pooler(url):
        # Render is a persistent process: reuse a few client-to-pooler connections.
        options.update(
            poolclass=QueuePool,
            pool_size=2,
            max_overflow=2,
            pool_timeout=10,
            pool_recycle=1800,
            pool_use_lifo=True,
        )
    return options


def alembic_config_url(url: URL) -> str:
    """Render the URL with its password for Alembic's in-memory configuration only."""
    return url.render_as_string(hide_password=False).replace("%", "%%")
