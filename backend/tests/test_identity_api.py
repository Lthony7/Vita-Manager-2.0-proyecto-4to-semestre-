from uuid import UUID, uuid4

from sqlalchemy import delete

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


def test_owner_can_create_role_and_tenant_user_without_owner_assignment(
    client, identity_data, settings, db_factory
) -> None:
    headers_token, _ = create_access_token(
        user_id=identity_data["user_id"],
        membership_id=identity_data["membership_a"],
        settings=settings,
    )
    headers = {"Authorization": f"Bearer {headers_token}"}
    role_response = client.post(
        "/api/v1/administration/roles",
        headers=headers,
        json={
            "name": "Vendedor",
            "description": "Atención",
            "permission_codes": ["clients:manage"],
        },
    )
    assert role_response.status_code == 201
    role = role_response.json()
    assert role["permission_codes"] == ["clients:manage"]

    user_response = client.post(
        "/api/v1/administration/users",
        headers=headers,
        json={
            "email": "staff@example.com",
            "full_name": "Persona de ventas",
            "password": "secure-password-2026",
            "role_ids": [role["id"]],
            "branch_ids": [str(identity_data["branch_a"])],
        },
    )
    assert user_response.status_code == 201
    user = user_response.json()
    assert user["role_names"] == ["Vendedor"]
    assert user["branch_names"] == ["Principal"]

    from app.core.security import verify_password
    from app.db.models import User

    with db_factory() as db:
        record = db.query(User).filter_by(email="staff@example.com").one()
        assert record.password_hash != "secure-password-2026"
        assert record.password_hash.startswith("$argon2")
        assert verify_password("secure-password-2026", record.password_hash)


def test_owner_role_and_foreign_branch_cannot_be_assigned(client, identity_data, settings) -> None:
    token, _ = create_access_token(
        user_id=identity_data["user_id"],
        membership_id=identity_data["membership_a"],
        settings=settings,
    )
    headers = {"Authorization": f"Bearer {token}"}
    owner_role = next(
        role
        for role in client.get("/api/v1/administration/roles", headers=headers).json()
        if role["is_system"]
    )
    attempted = client.post(
        "/api/v1/administration/users",
        headers=headers,
        json={
            "email": "intruder@example.com",
            "full_name": "Prueba",
            "password": "secure-password-2026",
            "role_ids": [owner_role["id"]],
            "branch_ids": [str(identity_data["branch_a"])],
        },
    )
    assert attempted.status_code == 403

    hidden_branch = client.post(
        "/api/v1/administration/users",
        headers=headers,
        json={
            "email": "branch@example.com",
            "full_name": "Prueba",
            "password": "secure-password-2026",
            "role_ids": [
                next(
                    role["id"]
                    for role in client.get("/api/v1/administration/roles", headers=headers).json()
                    if not role["is_system"]
                )
            ],
            "branch_ids": [str(identity_data["branch_a_hidden"])],
        },
    )
    assert hidden_branch.status_code == 403


def test_owner_can_delete_unused_custom_role(client, identity_data, settings) -> None:
    token, _ = create_access_token(
        user_id=identity_data["user_id"],
        membership_id=identity_data["membership_a"],
        settings=settings,
    )
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post(
        "/api/v1/administration/roles",
        headers=headers,
        json={"name": "Temporal", "permission_codes": ["clients:manage"]},
    )
    assert created.status_code == 201

    deleted = client.delete(f"/api/v1/administration/roles/{created.json()['id']}", headers=headers)

    assert deleted.status_code == 204
    roles = client.get("/api/v1/administration/roles", headers=headers).json()
    assert all(role["id"] != created.json()["id"] for role in roles)


def test_assigned_custom_role_cannot_be_deleted(client, identity_data, settings, db_factory):
    from app.db.models import MembershipRole

    token, _ = create_access_token(
        user_id=identity_data["user_id"],
        membership_id=identity_data["membership_a"],
        settings=settings,
    )
    headers = {"Authorization": f"Bearer {token}"}
    created = client.post(
        "/api/v1/administration/roles",
        headers=headers,
        json={"name": "Asignado", "permission_codes": ["clients:manage"]},
    )
    assert created.status_code == 201

    with db_factory() as db:
        db.add(
            MembershipRole(
                membership_id=identity_data["membership_a"],
                role_id=UUID(created.json()["id"]),
                company_id=identity_data["company_a"],
            )
        )
        db.commit()

    response = client.delete(
        f"/api/v1/administration/roles/{created.json()['id']}", headers=headers
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "role_in_use"
    assert any(
        role["id"] == created.json()["id"]
        for role in client.get("/api/v1/administration/roles", headers=headers).json()
    )


def test_system_roles_are_marked_and_cannot_be_deleted(
    client, identity_data, settings, db_factory
) -> None:
    from app.db.models import Role

    with db_factory() as db:
        db.add(
            Role(
                company_id=identity_data["company_a"],
                code="administrador",
                name="Administrador",
            )
        )
        db.commit()

    token, _ = create_access_token(
        user_id=identity_data["user_id"],
        membership_id=identity_data["membership_a"],
        settings=settings,
    )
    headers = {"Authorization": f"Bearer {token}"}
    roles = client.get("/api/v1/administration/roles", headers=headers).json()

    for role in roles:
        if role["code"] not in {"owner", "administrador"}:
            continue
        assert role["is_system"] is True
        response = client.delete(f"/api/v1/administration/roles/{role['id']}", headers=headers)
        assert response.status_code == 409
        assert response.json()["error"]["code"] == "system_role_protected"


def test_role_deletion_is_tenant_scoped(client, identity_data, settings) -> None:
    owner_a_token, _ = create_access_token(
        user_id=identity_data["user_id"],
        membership_id=identity_data["membership_a"],
        settings=settings,
    )
    owner_b_token, _ = create_access_token(
        user_id=identity_data["user_id"],
        membership_id=identity_data["membership_b"],
        settings=settings,
    )
    owner_a_headers = {"Authorization": f"Bearer {owner_a_token}"}
    owner_b_headers = {"Authorization": f"Bearer {owner_b_token}"}
    created = client.post(
        "/api/v1/administration/roles",
        headers=owner_a_headers,
        json={"name": "Privado", "permission_codes": []},
    )
    assert created.status_code == 201

    response = client.delete(
        f"/api/v1/administration/roles/{created.json()['id']}",
        headers=owner_b_headers,
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "role_not_found"


def test_non_owner_cannot_delete_roles(client, identity_data, settings, db_factory) -> None:
    from app.db.models import MembershipRole

    owner_token, _ = create_access_token(
        user_id=identity_data["user_id"],
        membership_id=identity_data["membership_a"],
        settings=settings,
    )
    owner_headers = {"Authorization": f"Bearer {owner_token}"}
    created = client.post(
        "/api/v1/administration/roles",
        headers=owner_headers,
        json={"name": "Protegido", "permission_codes": []},
    )
    assert created.status_code == 201

    with db_factory() as db:
        db.execute(
            delete(MembershipRole).where(
                MembershipRole.membership_id == identity_data["membership_a"]
            )
        )
        db.add(
            MembershipRole(
                membership_id=identity_data["membership_a"],
                role_id=identity_data["custom_role"],
                company_id=identity_data["company_a"],
            )
        )
        db.commit()

    response = client.delete(
        f"/api/v1/administration/roles/{created.json()['id']}",
        headers=owner_headers,
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "owner_required"
