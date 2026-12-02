from datetime import date, timedelta
from uuid import uuid4

from test_platform_access import provision, sign_in
from test_sales_cash_api import _headers

from app.modules.subscriptions.service import FEATURE_CODES


def create_plan(client, headers, **overrides):
    payload = {
        "code": f"plan-{uuid4().hex[:10]}",
        "name": "Plan de prueba",
        "description": "Plan aislado para pruebas",
        "price_monthly": "20.00",
        "billing_months": 1,
        "max_users": 10,
        "max_branches": 10,
        "max_products": 10,
        "features": list(FEATURE_CODES),
        "reason": "Alta de plan para pruebas aisladas",
    }
    payload.update(overrides)
    response = client.post("/api/v1/platform/plans", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def add_version(client, headers, plan_id, **overrides):
    payload = {
        "price_monthly": "30.00",
        "billing_months": 1,
        "max_users": 12,
        "max_branches": 12,
        "max_products": 12,
        "features": list(FEATURE_CODES),
        "reason": "Nueva versión del plan para pruebas",
    }
    payload.update(overrides)
    response = client.post(
        f"/api/v1/platform/plans/{plan_id}/versions", headers=headers, json=payload
    )
    assert response.status_code == 201, response.text
    return response.json()["version"]


def assign(client, headers, company_id, version_id, starts_on=None, **overrides):
    payload = {
        "plan_version_id": version_id,
        "starts_on": (starts_on or date.today()).isoformat(),
        "auto_renew": True,
        "reason": "Asignación de plan para pruebas",
    }
    payload.update(overrides)
    return client.put(
        f"/api/v1/platform/companies/{company_id}/subscription",
        headers=headers,
        json=payload,
    )


def test_plan_versions_are_audited_and_auditor_is_read_only(client, db_factory):
    provision(db_factory)
    headers = sign_in(client)
    plan = create_plan(client, headers, code="emprendedor", max_users=2)
    assert plan["versions_count"] == 1
    assert plan["latest_version"]["version"] == 1
    assert plan["latest_version"]["max_users"] == 2

    duplicate = client.post(
        "/api/v1/platform/plans",
        headers=headers,
        json={
            "code": "emprendedor",
            "name": "Duplicado",
            "price_monthly": "1.00",
            "features": list(FEATURE_CODES),
            "reason": "Intento duplicado de prueba",
        },
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "duplicate_plan_code"

    unknown_feature = client.post(
        "/api/v1/platform/plans",
        headers=headers,
        json={
            "code": "invalido",
            "name": "Plan inválido",
            "price_monthly": "1.00",
            "features": ["inventado"],
            "reason": "Validación de funcionalidades",
        },
    )
    assert unknown_feature.status_code == 422

    second = add_version(
        client, headers, plan["id"], price_monthly="35.50", max_users=5, features=["catalog"]
    )
    assert second["version"] == 2
    detail = client.get(f"/api/v1/platform/plans/{plan['id']}", headers=headers).json()
    assert [item["version"] for item in detail["versions"]] == [2, 1]
    assert detail["latest_version"]["price_monthly"] == "35.50"

    listing = client.get("/api/v1/platform/plans?search=emprendedor", headers=headers).json()
    assert listing["total"] == 1
    assert listing["items"][0]["versions_count"] == 2

    updated = client.put(
        f"/api/v1/platform/plans/{plan['id']}",
        headers=headers,
        json={
            "name": "Emprendedor actualizado",
            "description": "Catálogo actualizado",
            "status": "active",
            "reason": "Actualización de datos del plan",
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Emprendedor actualizado"
    subscribers = client.get(f"/api/v1/platform/plans/{plan['id']}/subscriptions", headers=headers)
    assert subscribers.status_code == 200
    assert subscribers.json()["total"] == 0

    provision(db_factory, email="auditor@example.com", role="auditor")
    auditor = sign_in(client, email="auditor@example.com")
    assert client.get("/api/v1/platform/plans", headers=auditor).status_code == 200
    forbidden = client.post(
        "/api/v1/platform/plans",
        headers=auditor,
        json={
            "code": "auditor",
            "name": "No permitido",
            "price_monthly": "1.00",
            "features": list(FEATURE_CODES),
            "reason": "Intento de auditor",
        },
    )
    assert forbidden.status_code == 403
    assert (
        client.put(
            f"/api/v1/platform/plans/{plan['id']}",
            headers=auditor,
            json={
                "name": "Cambio",
                "status": "inactive",
                "reason": "Intento de auditor",
            },
        ).status_code
        == 403
    )

    created_audit = client.get("/api/v1/platform/audit?action=plan_created", headers=headers).json()
    version_audit = client.get(
        "/api/v1/platform/audit?action=plan_version_created", headers=headers
    ).json()
    assert created_audit["total"] == 1
    assert version_audit["total"] == 1


def test_subscription_assignment_renewal_and_cancellation(
    client, db_factory, identity_data, settings
):
    provision(db_factory)
    headers = sign_in(client)
    plan = create_plan(client, headers, billing_months=1, price_monthly="20.00")
    response = assign(client, headers, identity_data["company_a"], plan["latest_version"]["id"])
    assert response.status_code == 200, response.text
    summary = response.json()
    assert summary["effective_status"] == "active"
    assert summary["allowed"] is True
    assert summary["plan"]["code"] == plan["code"]
    assert len(summary["periods"]) == 1
    usage = {item["key"]: item for item in summary["limits"]}
    assert usage["users"]["used"] == 1
    assert usage["branches"]["used"] == 2
    assert usage["products"]["used"] == 0
    listed = client.get("/api/v1/platform/subscriptions?state=active", headers=headers).json()
    assert listed["total"] == 1
    assert listed["items"][0]["status"] == "active"
    overview = client.get("/api/v1/platform/overview", headers=headers).json()
    assert overview["active_subscriptions"] == 1
    assert overview["monthly_recurring_revenue"] == "20.00"

    commercial = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    tenant_summary = client.get("/api/v1/subscription", headers=commercial)
    assert tenant_summary.status_code == 200
    assert tenant_summary.json()["effective_status"] == "active"
    assert client.get("/api/v1/auth/me", headers=commercial).status_code == 200

    first_end = summary["subscription"]["ends_on"]
    renewed = client.post(
        f"/api/v1/platform/companies/{identity_data['company_a']}/subscription/renew",
        headers=headers,
        json={"reason": "Renovación de prueba"},
    )
    assert renewed.status_code == 200, renewed.text
    renewed_summary = renewed.json()
    assert renewed_summary["subscription"]["ends_on"] > first_end
    assert len(renewed_summary["periods"]) == 2

    scheduled = client.post(
        f"/api/v1/platform/companies/{identity_data['company_a']}/subscription/cancel",
        headers=headers,
        json={"immediate": False, "reason": "Cancelación al vencimiento"},
    )
    assert scheduled.status_code == 200
    assert scheduled.json()["subscription"]["cancel_at_period_end"] is True
    assert client.get("/api/v1/auth/me", headers=commercial).status_code == 200
    again = client.post(
        f"/api/v1/platform/companies/{identity_data['company_a']}/subscription/cancel",
        headers=headers,
        json={"immediate": True, "reason": "Segundo intento"},
    )
    assert again.status_code == 200
    assert again.json()["effective_status"] == "canceled"
    assert again.json()["allowed"] is False

    blocked = client.get("/api/v1/auth/me", headers=commercial)
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "subscription_inactive"
    assert client.get("/api/v1/dashboard/summary", headers=commercial).status_code == 403

    same_day = assign(
        client,
        headers,
        identity_data["company_a"],
        plan["latest_version"]["id"],
    )
    assert same_day.status_code == 200, same_day.text
    assert same_day.json()["effective_status"] == "active"
    assert client.get("/api/v1/auth/me", headers=commercial).status_code == 200

    reactivated = client.post(
        f"/api/v1/platform/companies/{identity_data['company_a']}/subscription/renew",
        headers=headers,
        json={"reason": "Reactivación administrativa"},
    )
    assert reactivated.status_code == 200
    assert reactivated.json()["effective_status"] == "active"
    assert client.get("/api/v1/auth/me", headers=commercial).status_code == 200


def test_trial_and_past_due_statuses_allow_access(client, db_factory, identity_data, settings):
    provision(db_factory)
    headers = sign_in(client)
    plan = create_plan(client, headers)
    trial = assign(
        client,
        headers,
        identity_data["company_a"],
        plan["latest_version"]["id"],
        status="trial",
    )
    assert trial.status_code == 200, trial.text
    assert trial.json()["effective_status"] == "trial"
    assert trial.json()["allowed"] is True

    commercial = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    assert client.get("/api/v1/auth/me", headers=commercial).status_code == 200
    past_due = assign(
        client,
        headers,
        identity_data["company_a"],
        plan["latest_version"]["id"],
        status="past_due",
    )
    assert past_due.status_code == 200, past_due.text
    assert past_due.json()["effective_status"] == "past_due"
    assert past_due.json()["allowed"] is True
    assert client.get("/api/v1/auth/me", headers=commercial).status_code == 200


def test_expired_subscription_blocks_access_until_renewal(
    client, db_factory, identity_data, settings
):
    provision(db_factory)
    headers = sign_in(client)
    plan = create_plan(client, headers, billing_months=1)
    expired_start = date.today() - timedelta(days=45)
    response = assign(
        client,
        headers,
        identity_data["company_a"],
        plan["latest_version"]["id"],
        starts_on=expired_start,
    )
    assert response.status_code == 200
    assert response.json()["effective_status"] == "expired"
    assert response.json()["allowed"] is False

    commercial = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    blocked = client.get("/api/v1/auth/me", headers=commercial)
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "subscription_inactive"

    renewed = client.post(
        f"/api/v1/platform/companies/{identity_data['company_a']}/subscription/renew",
        headers=headers,
        json={"reason": "Reactivación tras vencimiento"},
    )
    assert renewed.status_code == 200
    assert renewed.json()["effective_status"] == "active"
    assert client.get("/api/v1/auth/me", headers=commercial).status_code == 200


def test_limits_apply_to_products_branches_and_users(client, db_factory, identity_data, settings):
    provision(db_factory)
    headers = sign_in(client)
    plan = create_plan(client, headers, max_users=1, max_branches=2, max_products=1)
    assigned = assign(client, headers, identity_data["company_a"], plan["latest_version"]["id"])
    assert assigned.status_code == 200

    commercial = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    first_product = client.post(
        "/api/v1/products",
        headers=commercial,
        json={"name": "Producto permitido", "sale_price": "1.00"},
    )
    assert first_product.status_code == 201, first_product.text
    second_product = client.post(
        "/api/v1/products",
        headers=commercial,
        json={"name": "Producto excedido", "sale_price": "2.00"},
    )
    assert second_product.status_code == 409
    assert second_product.json()["error"]["code"] == "plan_limit_reached"

    branch = client.post(
        f"/api/v1/platform/companies/{identity_data['company_a']}/branches",
        headers=headers,
        json={
            "name": "Sucursal excedida",
            "code": "THIRD",
            "reason": "Validación de límite de sucursales",
        },
    )
    assert branch.status_code == 409
    assert branch.json()["error"]["code"] == "plan_limit_reached"

    user = client.post(
        "/api/v1/administration/users",
        headers=commercial,
        json={
            "email": "new-user@example.com",
            "full_name": "Usuario Nuevo",
            "password": "isolated-password-123",
            "role_ids": [str(identity_data["custom_role"])],
            "branch_ids": [str(identity_data["branch_a"])],
        },
    )
    assert user.status_code == 409
    assert user.json()["error"]["code"] == "plan_limit_reached"

    upgraded = add_version(
        client,
        headers,
        plan["id"],
        max_users=3,
        max_branches=3,
        max_products=3,
    )
    upgraded_assignment = assign(
        client,
        headers,
        identity_data["company_a"],
        upgraded["id"],
    )
    assert upgraded_assignment.status_code == 200
    assert (
        client.post(
            "/api/v1/products",
            headers=commercial,
            json={"name": "Producto tras ampliación", "sale_price": "3.00"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/platform/companies/{identity_data['company_a']}/branches",
            headers=headers,
            json={
                "name": "Sucursal ampliada",
                "code": "THIRD",
                "reason": "Ampliación del plan",
            },
        ).status_code
        == 201
    )


def test_features_gate_modules_and_can_change_same_day(client, db_factory, identity_data, settings):
    provision(db_factory)
    headers = sign_in(client)
    plan = create_plan(client, headers, features=["catalog"])
    assigned = assign(client, headers, identity_data["company_a"], plan["latest_version"]["id"])
    assert assigned.status_code == 200

    commercial = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    blocked = client.get("/api/v1/dashboard/summary", headers=commercial)
    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "module_not_in_plan"
    assert client.get("/api/v1/products", headers=commercial).status_code == 200
    assert client.get("/api/v1/clients", headers=commercial).status_code == 403

    improved = add_version(client, headers, plan["id"], features=["catalog", "clients", "reports"])
    same_day = assign(client, headers, identity_data["company_a"], improved["id"])
    assert same_day.status_code == 200
    assert same_day.json()["plan"]["version"]["version"] == 2
    profile = client.get("/api/v1/auth/me", headers=commercial).json()
    assert profile["subscription_status"] == "active"
    assert "reports" in profile["features"]
    assert "cash" not in profile["features"]
    assert client.get("/api/v1/dashboard/summary", headers=commercial).status_code == 200
    assert client.get("/api/v1/clients", headers=commercial).status_code == 200
    available = client.get("/api/v1/platform/plans/versions/available", headers=headers)
    assert available.status_code == 200
    assert available.json()["items"][0]["plan_id"] == plan["id"]
    assert available.json()["items"][0]["version"] == 2


def test_unsubscribed_company_keeps_access_and_platform_visibility(
    client, db_factory, identity_data, settings
):
    provision(db_factory)
    headers = sign_in(client)
    commercial = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    summary = client.get("/api/v1/subscription", headers=commercial)
    assert summary.status_code == 200
    assert summary.json()["effective_status"] == "unsubscribed"
    assert summary.json()["allowed"] is True
    assert all(item["limit"] is None for item in summary.json()["limits"])
    assert (
        client.post(
            "/api/v1/products",
            headers=commercial,
            json={"name": "Producto sin plan", "sale_price": "1.50"},
        ).status_code
        == 201
    )

    overview = client.get("/api/v1/platform/overview", headers=headers).json()
    assert overview["active_subscriptions"] == 0
    assert overview["companies_without_subscription"] >= 1
    assert overview["monthly_recurring_revenue"] == "0.00"
    companies = client.get("/api/v1/platform/companies", headers=headers).json()
    item = next(
        company
        for company in companies["items"]
        if company["id"] == str(identity_data["company_a"])
    )
    assert item["subscription_status"] == "unsubscribed"
    assert item["plan_name"] is None

    assert client.get("/api/v1/platform/subscriptions", headers=headers).json()["total"] == 0
    commercial_platform = client.get("/api/v1/platform/subscriptions", headers=commercial)
    assert commercial_platform.status_code == 401


def test_auditor_cannot_change_subscriptions_and_period_overlap_is_rejected(
    client, db_factory, identity_data
):
    provision(db_factory)
    admin = sign_in(client)
    plan = create_plan(client, admin)
    version_id = plan["latest_version"]["id"]
    assert assign(client, admin, identity_data["company_a"], version_id).status_code == 200
    earlier = assign(
        client,
        admin,
        identity_data["company_a"],
        version_id,
        starts_on=date.today() - timedelta(days=1),
    )
    assert earlier.status_code == 409
    assert earlier.json()["error"]["code"] == "period_overlap"

    provision(db_factory, email="auditor@example.com", role="auditor")
    auditor = sign_in(client, email="auditor@example.com")
    assert (
        client.get(
            f"/api/v1/platform/companies/{identity_data['company_a']}/subscription",
            headers=auditor,
        ).status_code
        == 200
    )
    assert (
        client.put(
            f"/api/v1/platform/companies/{identity_data['company_a']}/subscription",
            headers=auditor,
            json={
                "plan_version_id": version_id,
                "starts_on": date.today().isoformat(),
                "reason": "Intento de auditor",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/platform/companies/{identity_data['company_a']}/subscription/renew",
            headers=auditor,
            json={"reason": "Intento de auditor"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/platform/companies/{identity_data['company_a']}/subscription/cancel",
            headers=auditor,
            json={"immediate": True, "reason": "Intento de auditor"},
        ).status_code
        == 403
    )
