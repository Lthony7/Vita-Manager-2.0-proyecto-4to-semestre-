from decimal import Decimal
from uuid import UUID

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import func, select
from test_platform_access import provision, sign_in
from test_sales_cash_api import _headers

from app.core.security import create_access_token, decode_access_token, hash_password
from app.db.models import (
    Company,
    Membership,
    MembershipBranch,
    MembershipRole,
    Permission,
    PlatformAccess,
    Product,
    Role,
    RolePermission,
    User,
)
from app.modules.catalog.router import list_inventory_movements
from app.modules.clients.router import create_client, list_clients
from app.modules.clients.schemas import ClientCreate
from app.modules.identity.context import (
    TenantContext,
    get_current_tenant_context,
    require_permission,
)
from app.modules.identity.management import create_membership, create_role, list_roles, update_role
from app.modules.identity.schemas import (
    MembershipCreate,
    RoleCreate,
    RoleUpdate,
    TokenRequest,
    TokenResponse,
)
from app.modules.identity.service import issue_user_token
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


def test_suspended_business_is_excluded_from_commercial_login(db_factory, identity_data, settings):
    with db_factory() as db:
        company = db.get(Company, identity_data["company_a"])
        assert company is not None
        company.status = "suspended"
        db.commit()
        credentials = {"email": "owner@example.com", "password": "correct-horse-21"}
        result = issue_user_token(TokenRequest(**credentials), db, settings)
        assert isinstance(result, TokenResponse)
        assert decode_access_token(result.access_token, settings) == (
            identity_data["user_id"],
            identity_data["membership_b"],
        )
        with pytest.raises(HTTPException) as denied:
            issue_user_token(
                TokenRequest(**credentials, membership_id=identity_data["membership_a"]),
                db,
                settings,
            )
        assert denied.value.status_code == 403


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
        for role in roles:
            if role.code not in {"manager", "seller", "warehouse"}:
                continue
            codes = {
                permissions[link.permission_id]
                for link in db.scalars(
                    select(RolePermission).where(RolePermission.role_id == role.id)
                )
            }
            assert codes == DEFAULT_BUSINESS_ROLES[role.code][2]
        manager = next(role for role in roles if role.code == "manager")
        seller = next(role for role in roles if role.code == "seller")
        warehouse = next(role for role in roles if role.code == "warehouse")
        assert manager.code == "manager"
        seller_context = TenantContext(
            user_id=identity_data["user_id"],
            membership_id=identity_data["membership_a"],
            company_id=company_id,
            company_name="Comercio Norte",
            branch_ids=frozenset({identity_data["branch_a"]}),
            role_codes=frozenset({seller.code}),
            permissions=DEFAULT_BUSINESS_ROLES["seller"][2],
        )
        assert require_permission("inventory:read")(seller_context) == seller_context
        assert (
            list_clients(
                search=None,
                state="active",
                page=1,
                page_size=20,
                context=seller_context,
                db=db,
            ).total
            == 0
        )
        with pytest.raises(HTTPException) as client_write_denied:
            create_client(ClientCreate(full_name="Cliente Nuevo"), seller_context, db)
        assert client_write_denied.value.status_code == 403
        product = Product(
            company_id=company_id,
            name="Artículo",
            sale_price=Decimal("1.00"),
        )
        db.add(product)
        db.flush()
        assert (
            list_inventory_movements(
                product.id,
                branch_id=None,
                page=1,
                date_from=None,
                date_to=None,
                context=seller_context,
                db=db,
            )
            == []
        )
        with pytest.raises(HTTPException) as denied:
            require_permission("inventory:manage")(seller_context)
        assert denied.value.status_code == 403
        warehouse_context = TenantContext(
            user_id=identity_data["user_id"],
            membership_id=identity_data["membership_a"],
            company_id=company_id,
            company_name="Comercio Norte",
            branch_ids=frozenset({identity_data["branch_a"]}),
            role_codes=frozenset({warehouse.code}),
            permissions=DEFAULT_BUSINESS_ROLES["warehouse"][2],
        )
        assert require_permission("inventory:read")(warehouse_context) == warehouse_context
        with pytest.raises(HTTPException):
            require_permission("sales:manage")(warehouse_context)


def test_business_manager_assigns_employee_roles_without_crossing_tenants(
    db_factory, identity_data, settings
):
    with db_factory() as db:
        create_business_roles(db, identity_data["company_a"])
        db.flush()
        manager = db.scalar(
            select(Role).where(
                Role.company_id == identity_data["company_a"], Role.code == "manager"
            )
        )
        seller = db.scalar(
            select(Role).where(Role.company_id == identity_data["company_a"], Role.code == "seller")
        )
        assert manager is not None and seller is not None
        manager_user = User(
            email="manager@example.com",
            full_name="Administradora Local",
            password_hash=hash_password("manager-password-2026"),
        )
        db.add(manager_user)
        db.flush()
        manager_membership = Membership(
            company_id=identity_data["company_a"], user_id=manager_user.id
        )
        db.add(manager_membership)
        db.flush()
        db.add_all(
            [
                MembershipRole(
                    membership_id=manager_membership.id,
                    role_id=manager.id,
                    company_id=identity_data["company_a"],
                ),
                MembershipBranch(
                    membership_id=manager_membership.id,
                    branch_id=identity_data["branch_a"],
                    company_id=identity_data["company_a"],
                ),
            ]
        )
        db.commit()
        token, _ = create_access_token(
            user_id=manager_user.id, membership_id=manager_membership.id, settings=settings
        )
        context = get_current_tenant_context(
            HTTPAuthorizationCredentials(scheme="Bearer", credentials=token), db, settings
        )
        assert context.role_codes == frozenset({"manager"})
        assert require_permission("users:manage")(context) == context
        assert require_permission("roles:manage")(context) == context
        assert len(list_roles(db, context)) >= 4
        niche_role = create_role(
            db,
            context,
            RoleCreate(name="Reparto", permission_codes=["catalog:read", "inventory:read"]),
        )
        updated = update_role(
            db,
            context,
            seller.id,
            RoleUpdate(
                name="Mostrador",
                permission_codes=[
                    "clients:manage",
                    "catalog:read",
                    "inventory:read",
                    "sales:manage",
                ],
            ),
        )
        assert updated.name == "Mostrador"
        with pytest.raises(HTTPException) as protected:
            update_role(db, context, manager.id, RoleUpdate(name="Recortado"))
        assert protected.value.status_code == 409
        member = create_membership(
            db,
            context,
            MembershipCreate(
                email="new-staff@example.com",
                full_name="Empleado Nuevo",
                password="secure-staff-password",
                role_ids=[seller.id, niche_role.id],
                branch_ids=[identity_data["branch_a"]],
            ),
        )
        assert member.company_id == identity_data["company_a"]
        assert {link.role_id for link in member.role_links} == {seller.id, niche_role.id}
        with pytest.raises(HTTPException) as reserved:
            create_role(
                db,
                context,
                RoleCreate(name="Acceso oculto", permission_codes=["users:manage"]),
            )
        assert reserved.value.status_code == 422
        with pytest.raises(HTTPException) as incomplete:
            create_role(
                db,
                context,
                RoleCreate(name="Venta incompleta", permission_codes=["sales:manage"]),
            )
        assert incomplete.value.status_code == 422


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
