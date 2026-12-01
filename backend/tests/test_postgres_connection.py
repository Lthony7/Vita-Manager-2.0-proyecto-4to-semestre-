import pytest
from database_support import test_database_url as safe_test_url
from sqlalchemy import create_engine, text


@pytest.mark.integration
def test_configured_postgresql_connection() -> None:
    database_url = safe_test_url()
    if not database_url:
        pytest.skip("Define TEST_DATABASE_URL para probar PostgreSQL real")
    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT 1")).scalar_one() == 1
    finally:
        engine.dispose()
