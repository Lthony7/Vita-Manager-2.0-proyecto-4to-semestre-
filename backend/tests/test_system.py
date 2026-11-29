from sqlalchemy import text


def test_liveness_does_not_require_database(client) -> None:
    response = client.get("/api/v1/system/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_database_session_can_execute_query(db_factory) -> None:
    with db_factory() as db:
        assert db.execute(text("SELECT 1")).scalar_one() == 1


def test_openapi_documents_foundation_routes(client) -> None:
    schema = client.get("/openapi.json").json()
    assert "/api/v1/auth/token" in schema["paths"]
    assert "/api/v1/auth/me" in schema["paths"]
    assert "/api/v1/system/health/ready" in schema["paths"]
