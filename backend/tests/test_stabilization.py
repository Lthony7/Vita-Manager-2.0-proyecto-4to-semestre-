from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import jwt
import pytest
from jwt import InvalidTokenError
from sqlalchemy import delete, func, select, text
from test_sales_cash_api import _headers, _ready_sale

from app.core.config import Settings
from app.core.security import create_access_token, decode_access_token, verify_password
from app.db.models import (
    Branch,
    Company,
    IdempotencyRequest,
    InventoryMovement,
    Membership,
    MembershipBranch,
    MembershipRole,
    Permission,
    RolePermission,
    User,
)
from app.db.session import get_db
from app.main import app


@pytest.fixture
def commercial(client, identity_data, settings):
    headers, customer, product = _ready_sale(client, identity_data, settings)
    branch = str(identity_data["branch_a"])
    supplier = client.post("/api/v1/suppliers", headers=headers, json={"name": "Proveedor"}).json()
    cash = client.post(
        "/api/v1/cash-sessions",
        headers=headers,
        json={"branch_id": branch, "opening_cash": "50.00"},
    ).json()
    sale_payload = {
        "branch_id": branch,
        "client_id": customer["id"],
        "lines": [{"product_id": product["id"], "quantity": 2}],
    }
    purchase_payload = {
        "branch_id": branch,
        "supplier_id": supplier["id"],
        "lines": [{"product_id": product["id"], "quantity": 2, "unit_cost": "1.00"}],
    }
    sale = client.post(
        "/api/v1/sales", headers={**headers, "Idempotency-Key": "fixture-sale"}, json=sale_payload
    ).json()
    purchase = client.post(
        "/api/v1/purchases",
        headers={**headers, "Idempotency-Key": "fixture-purchase"},
        json=purchase_payload,
    ).json()
    return headers, {
        "sale": ("/api/v1/sales", sale_payload),
        "purchase": ("/api/v1/purchases", purchase_payload),
        "sale_payment": (
            f"/api/v1/sales/{sale['id']}/payments",
            {"amount": "1.00", "method": "cash"},
        ),
        "purchase_payment": (
            f"/api/v1/purchases/{purchase['id']}/payments",
            {"amount": "1.00", "method": "cash"},
        ),
        "expense": (
            "/api/v1/expenses",
            {
                "branch_id": branch,
                "category": "Limpieza",
                "description": "Insumos",
                "amount": "1.00",
                "payment_method": "cash",
            },
        ),
        "cash": (
            f"/api/v1/cash-sessions/{cash['id']}/movements",
            {"movement_type": "income", "amount": "1.00", "description": "Aporte"},
        ),
        "inventory": (
            f"/api/v1/products/{product['id']}/movements",
            {
                "branch_id": branch,
                "movement_type": "entry",
                "quantity_delta": 1,
                "reason": "Ajuste autorizado",
            },
        ),
    }


@pytest.mark.parametrize(
    "operation",
    ["sale", "purchase", "sale_payment", "purchase_payment", "expense", "cash", "inventory"],
)
def test_replay_revalidates_branch_access(client, db_factory, identity_data, commercial, operation):
    headers, operations = commercial
    path, payload = operations[operation]
    headers = {**headers, "Idempotency-Key": f"replay-{operation}"}
    created = client.post(path, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    repeated = client.post(path, headers=headers, json=payload)
    assert repeated.status_code == 201
    assert repeated.json()["id"] == created.json()["id"]
    with db_factory() as db:
        db.execute(
            delete(MembershipBranch).where(
                MembershipBranch.membership_id == identity_data["membership_a"]
            )
        )
        db.commit()
    denied = client.post(path, headers=headers, json=payload)
    assert denied.status_code == 403


@pytest.mark.parametrize(
    "operation",
    ["sale", "purchase", "sale_payment", "purchase_payment", "expense", "cash", "inventory"],
)
def test_same_key_changed_payload_is_conflict(client, commercial, operation):
    headers, operations = commercial
    path, payload = operations[operation]
    headers = {**headers, "Idempotency-Key": f"changed-{operation}"}
    assert client.post(path, headers=headers, json=payload).status_code == 201
    changed = dict(payload)
    if "amount" in changed:
        changed["amount"] = "0.50"
    elif "quantity_delta" in changed:
        changed["quantity_delta"] = 2
    else:
        changed["notes"] = "Contenido diferente"
    response = client.post(path, headers=headers, json=changed)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "idempotency_key_reused"


def test_cross_company_identifiers_and_forged_fields(client, identity_data, settings, commercial):
    headers, operations = commercial
    other = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    for operation in ("sale", "purchase"):
        path, original = operations[operation]
        payload = {**original, "branch_id": str(identity_data["branch_b"])}
        response = client.post(
            path, headers={**other, "Idempotency-Key": f"foreign-{operation}"}, json=payload
        )
        assert response.status_code == 422
    for operation in ("sale_payment", "purchase_payment", "cash", "inventory"):
        path, payload = operations[operation]
        response = client.post(
            path, headers={**other, "Idempotency-Key": f"foreign-{operation}"}, json=payload
        )
        assert response.status_code in {403, 404}
    for field in ("company_id", "user_id", "roles"):
        response = client.post(
            "/api/v1/clients", headers=headers, json={"full_name": "Prueba", field: str(uuid4())}
        )
        assert response.status_code == 422
    sale_path = operations["sale_payment"][0].removesuffix("/payments")
    purchase_path = operations["purchase_payment"][0].removesuffix("/payments")
    for path in (sale_path, purchase_path, operations["cash"][0], operations["inventory"][0]):
        assert client.get(path, headers=other).status_code == 404
    assert client.get("/api/v1/sales", headers=other).json() == []
    assert client.get("/api/v1/purchases", headers=other).json() == []


def test_role_edit_and_no_cross_tenant_role_update(client, identity_data, settings):
    owner = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    other = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    created = client.post(
        "/api/v1/administration/roles",
        headers=owner,
        json={
            "name": "Ventas",
            "permission_codes": ["sales:manage", "clients:read", "catalog:read"],
        },
    )
    assert created.status_code == 201
    path = f"/api/v1/administration/roles/{created.json()['id']}"
    payload = {"name": "Caja", "permission_codes": ["cash:manage"]}
    assert client.put(path, headers=other, json=payload).status_code == 404
    updated = client.put(path, headers=owner, json=payload)
    assert updated.status_code == 200, updated.text
    assert updated.json()["permission_codes"] == ["cash:manage"]
    assert client.put(path, headers=owner, json=payload).status_code == 200


@pytest.mark.parametrize("entity", ["user", "membership", "company"])
def test_active_token_stops_working_when_identity_disabled(
    client, db_factory, identity_data, settings, entity
):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    with db_factory() as db:
        if entity == "user":
            db.get(User, identity_data["user_id"]).is_active = False
        elif entity == "membership":
            db.get(Membership, identity_data["membership_a"]).status = "suspended"
        else:
            db.get(Company, identity_data["company_a"]).status = "suspended"
        db.commit()
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 403


def test_permission_does_not_allow_privilege_escalation(
    client, db_factory, identity_data, settings
):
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
        permission = db.scalar(select(Permission).where(Permission.code == "users:manage"))
        db.add(RolePermission(role_id=identity_data["custom_role"], permission_id=permission.id))
        db.commit()
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    assert client.get("/api/v1/administration/users", headers=headers).status_code == 403
    assert client.get("/api/v1/sales", headers={**headers, "X-Role": "owner"}).status_code == 403


def test_validation_does_not_echo_credentials(client, caplog):
    secret = "private-canary-not-to-log"
    response = client.post(
        "/api/v1/auth/token", json={"email": "invalid", "password": secret, "roles": [secret]}
    )
    assert response.status_code == 422
    assert secret not in response.text
    assert secret not in caplog.text
    assert "input" not in response.json()["error"]["details"][0]
    assert response.headers["X-Request-ID"]


def test_unexpected_error_is_sanitized(client, caplog):
    secret = "private-exception-canary"

    def broken_db():
        raise RuntimeError(secret)

    old = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = broken_db
    try:
        response = client.get(
            "/api/v1/system/health/ready", headers={"Origin": "https://web.example.test"}
        )
        assert response.headers["Access-Control-Allow-Origin"] == "https://web.example.test"
        assert response.status_code == 500
        assert secret not in response.text
        assert secret not in caplog.text
        assert response.headers["X-Request-ID"]
    finally:
        app.dependency_overrides[get_db] = old


def test_cors_allows_idempotency_and_denies_foreign_origin(client):
    headers = {
        "Origin": "https://web.example.test",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type,idempotency-key",
    }
    assert client.options("/api/v1/sales", headers=headers).status_code == 200
    assert (
        client.options(
            "/api/v1/sales", headers={**headers, "Origin": "https://evil.example.test"}
        ).status_code
        == 400
    )


@pytest.mark.parametrize(
    "claim,value",
    [
        ("aud", "other-app"),
        ("iss", "other-issuer"),
        ("mid", "invalid-uuid"),
        ("sub", "invalid-uuid"),
    ],
)
def test_jwt_rejects_invalid_claims(settings, claim, value):
    token, _ = create_access_token(user_id=uuid4(), membership_id=uuid4(), settings=settings)
    claims = jwt.decode(token, options={"verify_signature": False})
    claims[claim] = value
    altered = jwt.encode(claims, settings.jwt_secret_key.get_secret_value(), algorithm="HS256")
    with pytest.raises(InvalidTokenError):
        decode_access_token(altered, settings)


def test_malformed_hash_is_not_accepted():
    assert not verify_password("secret", "plaintext-password")


def test_production_configuration_rejects_missing_secrets(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("JWT_SECRET_KEY", "")
    with pytest.raises(ValueError):
        Settings(_env_file=None, app_environment="production")


def test_rollback_removes_request_reservation(client, db_factory, identity_data, settings):
    headers, customer, product = _ready_sale(client, identity_data, settings)
    payload = {
        "branch_id": str(identity_data["branch_a"]),
        "client_id": customer["id"],
        "lines": [{"product_id": product["id"], "quantity": 9}],
    }
    response = client.post(
        "/api/v1/sales", headers={**headers, "Idempotency-Key": "failed-sale"}, json=payload
    )
    assert response.status_code == 409
    with db_factory() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(IdempotencyRequest)
                .where(IdempotencyRequest.key == "failed-sale")
            )
            == 0
        )
        assert (
            db.scalar(
                select(func.sum(InventoryMovement.quantity_delta)).where(
                    InventoryMovement.product_id == UUID(product["id"])
                )
            )
            == 8
        )


@pytest.mark.integration
@pytest.mark.parametrize("same_key", [True, False])
def test_postgresql_concurrent_sales_preserve_stock(
    client, db_factory, identity_data, settings, same_key
):
    with db_factory() as db:
        if db.get_bind().dialect.name != "postgresql":
            pytest.skip("Requiere PostgreSQL local de pruebas")
    headers, customer, product = _ready_sale(client, identity_data, settings)
    payload = {
        "branch_id": str(identity_data["branch_a"]),
        "client_id": customer["id"],
        "lines": [{"product_id": product["id"], "quantity": 6}],
    }

    def send(index):
        key = "concurrent-same" if same_key else f"concurrent-{index}"
        return client.post(
            "/api/v1/sales", headers={**headers, "Idempotency-Key": key}, json=payload
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(send, range(2)))
    assert sorted(r.status_code for r in responses) == ([201, 201] if same_key else [201, 409])
    if same_key:
        assert responses[0].json()["id"] == responses[1].json()["id"]
    assert client.get("/api/v1/products", headers=headers).json()[0]["stock"] == 2


def test_readiness_checks_schema(client, db_factory):
    with db_factory() as db:
        postgres = db.get_bind().dialect.name == "postgresql"
    response = client.get("/api/v1/system/health/ready")
    assert response.status_code == (200 if postgres else 503)
    if postgres:
        with db_factory() as db:
            db.execute(text("UPDATE alembic_version SET version_num = 'outdated'"))
            db.commit()
        assert client.get("/api/v1/system/health/ready").status_code == 503


def test_sqlite_migration_chain_and_cash_index():
    from database_support import migrate
    from sqlalchemy import create_engine, inspect

    from app.modules.platform.tenants import DEFAULT_BUSINESS_ROLES

    engine = create_engine("sqlite+pysqlite:///:memory:")
    try:
        with engine.begin() as connection:
            migrate(connection)
            migrate(connection)
            assert (
                connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                == "20261204_0018"
            )
            assert (
                connection.execute(
                    text(
                        "SELECT count(*) FROM permissions "
                        "WHERE code IN ('clients:read', 'inventory:read')"
                    )
                ).scalar_one()
                == 2
            )
            migrated_permissions = set(
                connection.execute(text("SELECT code FROM permissions")).scalars()
            )
            required_business_permissions = set().union(
                *(template[2] for template in DEFAULT_BUSINESS_ROLES.values())
            )
            assert required_business_permissions <= migrated_permissions
            index = next(
                item
                for item in inspect(connection).get_indexes("cash_sessions")
                if item["name"] == "uq_cash_sessions_one_open_per_branch"
            )
            assert str(index["dialect_options"]["sqlite_where"]) == "status = 'open'"
    finally:
        engine.dispose()


@pytest.mark.integration
def test_postgresql_migrations_match_models(db_factory):
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext

    from app.db.base import Base

    with db_factory() as db:
        if db.get_bind().dialect.name != "postgresql":
            pytest.skip("Requiere PostgreSQL local de pruebas")
        differences = compare_metadata(MigrationContext.configure(db.connection()), Base.metadata)
        assert differences == []


def test_signed_token_cannot_substitute_membership_user(client, identity_data, settings):
    headers = _headers(uuid4(), identity_data["membership_a"], settings)
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 403


def test_inactive_branch_blocks_new_and_replayed_operation(
    client, db_factory, identity_data, commercial
):
    headers, operations = commercial
    path, payload = operations["expense"]
    headers = {**headers, "Idempotency-Key": "inactive-branch-expense"}
    assert client.post(path, headers=headers, json=payload).status_code == 201
    with db_factory() as db:
        db.get(Branch, identity_data["branch_a"]).status = "inactive"
        db.commit()
    assert client.post(path, headers=headers, json=payload).status_code == 403
    assert (
        client.post(
            path, headers={**headers, "Idempotency-Key": "inactive-new-expense"}, json=payload
        ).status_code
        == 403
    )


def test_legacy_operation_without_fingerprint_fails_closed(client, db_factory, commercial):
    headers, operations = commercial
    path, payload = operations["sale"]
    with db_factory() as db:
        db.execute(delete(IdempotencyRequest).where(IdempotencyRequest.key == "fixture-sale"))
        db.commit()
    response = client.post(
        path, headers={**headers, "Idempotency-Key": "fixture-sale"}, json=payload
    )
    assert response.status_code == 409


@pytest.mark.integration
def test_postgresql_concurrent_payments_cannot_overpay(
    client, db_factory, identity_data, settings, commercial
):
    with db_factory() as db:
        if db.get_bind().dialect.name != "postgresql":
            pytest.skip("Requiere PostgreSQL local de pruebas")
    headers, operations = commercial
    path, _ = operations["sale_payment"]

    def send(index):
        return client.post(
            path,
            headers={**headers, "Idempotency-Key": f"concurrent-pay-{index}"},
            json={"amount": "3.00", "method": "cash"},
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(send, range(2)))
    assert sorted(r.status_code for r in responses) == [201, 409]
    assert (
        client.get(path.removesuffix("/payments"), headers=headers).json()["balance_due"] == "1.70"
    )


def test_non_ascii_initial_setup_key_returns_controlled_error(client, settings):
    from pydantic import SecretStr

    settings.initial_admin_setup_key = SecretStr("a" * 48)
    response = client.post(
        "/api/v1/auth/initial-setup",
        json={
            "setup_key": "ñ" * 48,
            "owners": [
                {
                    "email": f"owner{index}@example.com",
                    "full_name": "Propietario",
                    "password": "test-password-for-owner",
                }
                for index in range(3)
            ],
        },
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "invalid_setup_key"
