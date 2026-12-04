from uuid import UUID

from sqlalchemy import func, select
from test_platform_access import provision, sign_in
from test_sales_cash_api import _headers

from app.db.models import Membership, Permission, PlatformAccess, Role, RolePermission, User
from app.modules.platform.context import PlatformContext
from app.modules.platform.tenants import (
    DEFAULT_BUSINESS_ROLES,
    CompanyCreate,
    create_business_roles,
    create_company,
)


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


def test_business_role_templates_are_scoped_and_repeatable(db_factory, identity_data):
    with db_factory() as db:
        company_id = identity_data["company_a"]
        owner = create_business_roles(db, company_id)
        db.flush()
        roles = list(db.scalars(select(Role).where(Role.company_id == company_id)))
        assert {"owner", *DEFAULT_BUSINESS_ROLES}.issubset({role.code for role in roles})
        assert owner.company_id == company_id
        before = db.scalar(select(func.count()).select_from(RolePermission))
        assert create_business_roles(db, company_id).id == owner.id
        db.flush()
        assert db.scalar(select(func.count()).select_from(RolePermission)) == before
        permissions = {item.id: item.code for item in db.scalars(select(Permission))}
        seller = next(role for role in roles if role.code == "seller")
        seller_codes = {
            permissions[link.permission_id]
            for link in db.scalars(
                select(RolePermission).where(RolePermission.role_id == seller.id)
            )
        }
        assert seller_codes == DEFAULT_BUSINESS_ROLES["seller"][2]


def test_platform_creates_a_separate_business_with_owner_and_branch(db_factory, identity_data):
    with db_factory() as db:
        db.add(PlatformAccess(user_id=identity_data["user_id"], role="administrator"))
        db.commit()
        result = create_company(
            CompanyCreate.model_validate(company_payload()),
            PlatformContext(user_id=identity_data["user_id"], role="administrator", version=1),
            db,
        )
        company_id = result["id"]
        assert company_id not in {identity_data["company_a"], identity_data["company_b"]}
        member = db.scalar(select(Membership).where(Membership.company_id == company_id))
        assert member is not None
        assert member.user.email == "new-owner@example.com"
        assert {
            role.code for role in db.scalars(select(Role).where(Role.company_id == company_id))
        } == {"owner", *DEFAULT_BUSINESS_ROLES}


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
        roles = list(db.scalars(select(Role).where(Role.company_id == UUID(company_id))))
        assert {role.code for role in roles} == {"owner", *DEFAULT_BUSINESS_ROLES}
        permissions = {item.id: item.code for item in db.scalars(select(Permission))}
        for role in roles:
            assigned = {
                permissions[link.permission_id]
                for link in db.scalars(
                    select(RolePermission).where(RolePermission.role_id == role.id)
                )
            }
            if role.code == "owner":
                assert "users:manage" in assigned and "roles:manage" in assigned
            else:
                assert assigned == DEFAULT_BUSINESS_ROLES[role.code][2]
        assert create_business_roles(db, UUID(company_id)).id == next(
            role.id for role in roles if role.code == "owner"
        )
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
