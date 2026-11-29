from uuid import uuid4

from app.core.security import create_access_token


def test_login_rejects_incorrect_password(client, identity_data) -> None:
    response = client.post(
        "/api/v1/auth/token",
        json={"email": "owner@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_login_requires_explicit_membership_when_user_has_several(client, identity_data) -> None:
    response = client.post(
        "/api/v1/auth/token",
        json={"email": "owner@example.com", "password": "correct-horse-21"},
    )
    assert response.status_code == 200
    choices = response.json()
    assert len(choices) == 2
    assert all("access_token" not in choice for choice in choices)


def test_login_rejects_membership_owned_by_another_user(client, identity_data) -> None:
    response = client.post(
        "/api/v1/auth/token",
        json={
            "email": "owner@example.com",
            "password": "correct-horse-21",
            "membership_id": str(uuid4()),
        },
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "invalid_membership"


def test_me_uses_membership_tenant_not_client_company_header(
    client, identity_data, settings
) -> None:
    token, _ = create_access_token(
        user_id=identity_data["user_id"],
        membership_id=identity_data["membership_a"],
        settings=settings,
    )
    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
            "X-Company-ID": str(identity_data["company_b"]),
        },
    )
    assert response.status_code == 200
    profile = response.json()
    assert profile["company_id"] == str(identity_data["company_a"])
    assert profile["company_name"] == "Comercio Norte"
    assert profile["branch_ids"] == [str(identity_data["branch_a"])]
    assert profile["role_codes"] == ["owner"]
    assert profile["permissions"] == ["company:read"]


def test_me_requires_bearer_token(client) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
