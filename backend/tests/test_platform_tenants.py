from uuid import UUID

from sqlalchemy import select
from test_platform_access import provision, sign_in
from test_sales_cash_api import _headers

from app.db.models import Membership, User


def company_payload(**changes):
    return {
        "legal_name": "Empresa real de prueba aislada",
        "owner_email": "new-owner@example.com",
        "owner_name": "Propietario Prueba",
        "owner_password": "isolated-owner-password",
        "branch_name": "Matriz",
        "branch_code": "MAIN",
        "reason": "Alta de empresa de prueba",
        **changes,
    }


def test_company_lifecycle_and_explicit_owner(client, db_factory, identity_data, settings):
    provision(db_factory)
    headers = sign_in(client)
    created = client.post("/api/v1/platform/companies", headers=headers, json=company_payload())
    assert created.status_code == 201, created.text
    company_id = created.json()["id"]
    url = f"/api/v1/platform/companies/{company_id}"
    details = client.get(url, headers=headers).json()
    assert len(details["branches"]) == len(details["memberships"]) == 1
    with db_factory() as db:
        owner = db.scalar(select(User).where(User.email == "new-owner@example.com"))
        assert owner.password_hash != "isolated-owner-password"
        member = db.scalar(select(Membership).where(Membership.company_id == UUID(company_id)))
        commercial = _headers(owner.id, member.id, settings)
    assert client.get("/api/v1/auth/me", headers=commercial).status_code == 200
    suspended = client.put(
        url,
        headers=headers,
        json={
            "legal_name": "Empresa suspendida",
            "status": "suspended",
            "reason": "Suspensión administrativa",
        },
    )
    assert suspended.status_code == 200
    assert client.get("/api/v1/auth/me", headers=commercial).status_code == 403
    assert client.get(url, headers=headers).json()["memberships"] == details["memberships"]
    assert (
        client.post(
            "/api/v1/platform/companies", headers=headers, json=company_payload()
        ).status_code
        == 409
    )


def test_branch_and_membership_boundaries(client, db_factory, identity_data):
    provision(db_factory)
    headers = sign_in(client)
    url = f"/api/v1/platform/companies/{identity_data['company_a']}"
    details = client.get(url, headers=headers).json()
    body = {"name": "Nueva sucursal", "code": "third", "reason": "Nueva sucursal autorizada"}
    assert client.post(url + "/branches", headers=headers, json=body).status_code == 201
    assert client.post(url + "/branches", headers=headers, json=body).status_code == 409
    assert (
        client.put(
            url + f"/branches/{identity_data['branch_b']}", headers=headers, json=body
        ).status_code
        == 404
    )
    owner_role = next(r["id"] for r in details["roles"] if r["code"] == "owner")
    member = {
        "email": "owner@example.com",
        "role_ids": [owner_role],
        "branch_ids": [str(identity_data["branch_b"])],
        "reason": "Reasignación de prueba",
    }
    assert client.put(url + "/memberships", headers=headers, json=member).status_code == 422
    member.update(branch_ids=[str(identity_data["branch_a"])], status="suspended")
    assert client.put(url + "/memberships", headers=headers, json=member).status_code == 409
    member.update(status="active")
    assert client.put(url + "/memberships", headers=headers, json=member).status_code == 200


def test_auditor_and_commercial_cannot_manage_companies(
    client, db_factory, identity_data, settings
):
    provision(db_factory, role="auditor")
    auditor = sign_in(client)
    url = f"/api/v1/platform/companies/{identity_data['company_a']}"
    assert client.get(url, headers=auditor).status_code == 200
    assert (
        client.put(
            url,
            headers=auditor,
            json={"legal_name": "No autorizado", "reason": "Cambio no autorizado"},
        ).status_code
        == 403
    )
    commercial = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    assert client.get(url, headers=commercial).status_code == 401
