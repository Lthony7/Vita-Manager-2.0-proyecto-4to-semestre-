from app.core.security import create_access_token


def _headers(user_id, membership_id, settings, company_id=None):
    token, _ = create_access_token(user_id=user_id, membership_id=membership_id, settings=settings)
    headers = {"Authorization": f"Bearer {token}"}
    if company_id is not None:
        headers["X-Company-ID"] = str(company_id)
    return headers


def test_owner_can_create_search_update_and_deactivate_client(
    client, identity_data, settings
) -> None:
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    created = client.post(
        "/api/v1/clients",
        headers=headers,
        json={
            "full_name": "  Ana Pérez  ",
            "document_type": "cedula",
            "document_number": "0912345678",
            "email": "ANA@example.com",
        },
    )
    assert created.status_code == 201
    record = created.json()
    assert record["full_name"] == "Ana Pérez"
    assert record["document_type"] == "cedula"
    assert record["email"] == "ana@example.com"

    result = client.get("/api/v1/clients?search=091234", headers=headers)
    assert result.status_code == 200
    assert result.json()["total"] == 1

    updated = client.put(
        f"/api/v1/clients/{record['id']}",
        headers=headers,
        json={
            "full_name": "Ana Pérez López",
            "document_type": "cedula",
            "document_number": "0912345678",
            "email": None,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Ana Pérez López"

    removed = client.delete(f"/api/v1/clients/{record['id']}", headers=headers)
    assert removed.status_code == 204
    assert client.get("/api/v1/clients", headers=headers).json()["total"] == 0


def test_company_scope_cannot_be_overridden_by_header_or_cross_company_id(
    client, identity_data, settings
) -> None:
    owner_headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    created = client.post(
        "/api/v1/clients",
        headers=owner_headers,
        json={"full_name": "Cliente Privado"},
    )
    assert created.status_code == 201
    other_company_headers = _headers(
        identity_data["user_id"],
        identity_data["membership_b"],
        settings,
        company_id=identity_data["company_a"],
    )
    response = client.get(f"/api/v1/clients/{created.json()['id']}", headers=other_company_headers)
    assert response.status_code == 404


def test_client_document_number_is_unique_within_company(client, identity_data, settings) -> None:
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    payload = {
        "full_name": "Cliente Uno",
        "document_type": "ruc",
        "document_number": "1791234567001",
    }
    assert client.post("/api/v1/clients", headers=headers, json=payload).status_code == 201
    duplicate = client.post(
        "/api/v1/clients", headers=headers, json={**payload, "full_name": "Cliente Dos"}
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "duplicate_client_document"


def test_foreign_passport_and_document_pair_validation(client, identity_data, settings) -> None:
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    created = client.post(
        "/api/v1/clients",
        headers=headers,
        json={
            "full_name": "Cliente Extranjero",
            "document_type": "passport",
            "document_number": "AB-123456",
        },
    )
    assert created.status_code == 201
    assert created.json()["document_type"] == "passport"
    assert created.json()["document_number"] == "AB-123456"

    updated = client.put(
        f"/api/v1/clients/{created.json()['id']}",
        headers=headers,
        json={
            "full_name": "Cliente Extranjero",
            "document_type": "other",
            "document_number": "ID-789",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["document_type"] == "other"

    for invalid in (
        {"document_number": "0912345678"},
        {"document_type": "passport"},
        {"document_type": "cedula", "document_number": "AB123"},
        {"document_type": "ruc", "document_number": "0912345678"},
        {"document_type": "unknown", "document_number": "123"},
    ):
        response = client.post(
            "/api/v1/clients", headers=headers, json={"full_name": "Inválido", **invalid}
        )
        assert response.status_code == 422
