from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
import pytest
from fastapi import HTTPException
from sqlalchemy import func, select
from test_sales_cash_api import _headers

from app.commands.platform_admin import provision_account
from app.core.security import create_platform_token, verify_password
from app.db.models import Membership, PlatformAccess, PlatformAuditEvent, User
from app.modules.platform.schemas import AccessUpdate
from app.modules.platform.service import set_access

PASSWORD = "platform-test-only-password"


def provision(db_factory, email="platform@example.com", role="administrator"):
    with db_factory() as db:
        access = provision_account(
            db,
            email=email,
            role=role,
            reason="Alta para pruebas aisladas",
            full_name="Cuenta de prueba",
            password=PASSWORD,
        )
        db.commit()
        return access.user_id


def sign_in(client, email="platform@example.com", password=PASSWORD):
    response = client.post(
        "/api/v1/platform/auth/token", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_company_owner_has_no_implicit_global_access(client, settings, identity_data, db_factory):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    for path in ("overview", "companies", "administrators", "audit", "auth/me"):
        assert client.get("/api/v1/platform/" + path).status_code == 401
        assert (
            client.get(
                "/api/v1/platform/" + path, headers={**headers, "X-Role": "administrator"}
            ).status_code
            == 401
        )
    response = client.post(
        "/api/v1/platform/auth/token",
        json={"email": "owner@example.com", "password": "correct-horse-21"},
    )
    missing = client.post(
        "/api/v1/platform/auth/token",
        json={"email": "missing@example.com", "password": "correct-horse-21"},
    )
    assert response.status_code == missing.status_code == 401
    assert response.json() == missing.json()
    assert (
        client.post(
            "/api/v1/platform/auth/token",
            json={
                "email": "owner@example.com",
                "password": "correct-horse-21",
                "role": "administrator",
            },
        ).status_code
        == 422
    )
    with db_factory() as db:
        assert db.scalar(select(func.count()).select_from(PlatformAccess)) == 0


def test_operator_provisions_identity_without_commercial_membership(db_factory):
    user_id = provision(db_factory)
    with db_factory() as db:
        user = db.get(User, user_id)
        assert user.password_hash != PASSWORD and verify_password(PASSWORD, user.password_hash)
        assert (
            db.scalar(
                select(func.count()).select_from(Membership).where(Membership.user_id == user_id)
            )
            == 0
        )
        event = db.scalar(select(PlatformAuditEvent))
        assert event.source == "operator_cli" and event.actor_user_id is None
        assert PASSWORD not in str(event.details)
        old_hash = user.password_hash
        provision_account(db, email=user.email, role="administrator", reason="Repetición explícita")
        db.commit()
        assert db.get(User, user_id).password_hash == old_hash
        assert db.scalar(select(func.count()).select_from(PlatformAuditEvent)) == 1
        with pytest.raises(ValueError):
            provision_account(
                db,
                email=user.email,
                role="administrator",
                reason="Intento de reemplazo",
                password="replacement-not-allowed",
            )


def test_explicit_grant_preserves_existing_owner_and_credentials(
    client, db_factory, identity_data, settings
):
    provision(db_factory)
    admin = sign_in(client)
    with db_factory() as db:
        before = db.get(User, identity_data["user_id"]).password_hash
    response = client.post(
        "/api/v1/platform/administrators",
        headers=admin,
        json={
            "email": "owner@example.com",
            "role": "auditor",
            "is_active": True,
            "reason": "Autorizar auditor del proyecto",
        },
    )
    assert response.status_code == 201
    auditor = sign_in(client, "owner@example.com", "correct-horse-21")
    assert client.get("/api/v1/platform/overview", headers=auditor).status_code == 200
    # Global tokens cannot enter any tenant, even if the identity also owns a company.
    for path in ("auth/me", "clients", "sales", "administration/users"):
        assert client.get("/api/v1/" + path, headers=auditor).status_code == 401
    tenant = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    assert client.get("/api/v1/auth/me", headers=tenant).status_code == 200
    with db_factory() as db:
        assert db.get(User, identity_data["user_id"]).password_hash == before
        event = db.scalar(
            select(PlatformAuditEvent).where(
                PlatformAuditEvent.action == "access_granted", PlatformAuditEvent.source == "api"
            )
        )
        assert event.entity_id == identity_data["user_id"] and event.actor_user_id is not None


def test_auditor_reads_metadata_but_cannot_manage_access(client, db_factory, identity_data):
    admin_id = provision(db_factory)
    provision(db_factory, "auditor@example.com", "auditor")
    headers = sign_in(client, "auditor@example.com")
    result = client.get("/api/v1/platform/companies?search=Norte", headers=headers)
    assert result.status_code == 200 and result.json()["total"] == 1
    assert result.json()["items"][0]["id"] == str(identity_data["company_a"])
    assert client.get("/api/v1/platform/companies?search=%25", headers=headers).json()["total"] == 0
    for path in ("overview", "administrators", "audit"):
        assert client.get("/api/v1/platform/" + path, headers=headers).status_code == 200
    payload = {"role": "auditor", "is_active": False, "reason": "No autorizado por perfil"}
    assert (
        client.put(
            f"/api/v1/platform/administrators/{admin_id}", headers=headers, json=payload
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/platform/administrators",
            headers=headers,
            json={**payload, "email": "owner@example.com"},
        ).status_code
        == 403
    )


def test_revocation_reactivation_and_logout_invalidate_global_tokens(
    client, db_factory, identity_data, settings
):
    provision(db_factory)
    user_id = provision(db_factory, "auditor@example.com", "auditor")
    admin = sign_in(client)
    old = sign_in(client, "auditor@example.com")
    path = f"/api/v1/platform/administrators/{user_id}"
    payload = {"role": "auditor", "is_active": False, "reason": "Suspensión autorizada"}
    assert client.put(path, headers=admin, json=payload).status_code == 200
    assert client.get("/api/v1/platform/auth/me", headers=old).status_code == 401
    assert client.put(path, headers=admin, json={**payload, "is_active": True}).status_code == 200
    assert client.get("/api/v1/platform/auth/me", headers=old).status_code == 401
    current = sign_in(client, "auditor@example.com")
    assert client.post("/api/v1/platform/auth/logout", headers=current).status_code == 204
    assert client.get("/api/v1/platform/auth/me", headers=current).status_code == 401
    tenant = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    assert client.get("/api/v1/auth/me", headers=tenant).status_code == 200


def test_self_change_and_last_administrator_protection(client, db_factory):
    user_id = provision(db_factory)
    admin = sign_in(client)
    payload = {"role": "auditor", "is_active": True, "reason": "Cambio de perfil global"}
    result = client.put(f"/api/v1/platform/administrators/{user_id}", headers=admin, json=payload)
    assert (
        result.status_code == 409 and result.json()["error"]["code"] == "self_access_change_denied"
    )
    with db_factory() as db:
        with pytest.raises(HTTPException) as error:
            set_access(db, user_id, AccessUpdate(**payload), actor=None)
        assert error.value.detail["code"] == "last_platform_administrator"


def test_failed_platform_logins_are_limited_and_do_not_leak_passwords(client, db_factory, caplog):
    user_id = provision(db_factory)
    wrong = "wrong-platform-password-do-not-log"
    for _ in range(5):
        assert (
            client.post(
                "/api/v1/platform/auth/token",
                json={"email": "platform@example.com", "password": wrong},
            ).status_code
            == 401
        )
    assert (
        client.post(
            "/api/v1/platform/auth/token",
            json={"email": "platform@example.com", "password": PASSWORD},
        ).status_code
        == 401
    )
    with db_factory() as db:
        access = db.get(PlatformAccess, user_id)
        assert access.failed_attempts == 5 and access.blocked_until is not None
        access.blocked_until = datetime.now(UTC) - timedelta(seconds=1)
        db.commit()
    sign_in(client)
    assert wrong not in caplog.text and PASSWORD not in caplog.text
    with db_factory() as db:
        assert db.get(PlatformAccess, user_id).failed_attempts == 0


@pytest.mark.parametrize(
    "change",
    [
        {"scope": "tenant"},
        {"aud": ["traceflow-web:platform"]},
        {"pver": True},
        {"pver": "1"},
        {"mid": "unexpected"},
    ],
)
def test_platform_tokens_require_separate_strict_claims(client, db_factory, settings, change):
    user_id = provision(db_factory)
    token, _ = create_platform_token(user_id=user_id, version=1, settings=settings)
    claims = jwt.decode(token, options={"verify_signature": False})
    claims.update(change)
    invalid = jwt.encode(claims, settings.jwt_secret_key.get_secret_value(), algorithm="HS256")
    assert (
        client.get(
            "/api/v1/platform/overview", headers={"Authorization": f"Bearer {invalid}"}
        ).status_code
        == 401
    )


def test_disabled_identity_cannot_use_platform_token(client, db_factory):
    user_id = provision(db_factory)
    headers = sign_in(client)
    with db_factory() as db:
        db.get(User, user_id).is_active = False
        db.commit()
    assert client.get("/api/v1/platform/overview", headers=headers).status_code == 401


def test_global_audit_filters_pagination_and_no_commercial_mutation(
    client, db_factory, identity_data
):
    user_id = provision(db_factory)
    headers = sign_in(client)
    with db_factory() as db:
        for _ in range(23):
            db.add(
                PlatformAuditEvent(
                    actor_user_id=user_id,
                    source="api",
                    action="sessions_revoked",
                    entity_type="platform_access",
                    entity_id=user_id,
                    reason="Evento aislado para paginación",
                    details={},
                )
            )
        db.commit()
    first = client.get("/api/v1/platform/audit?action=sessions_revoked", headers=headers).json()
    second = client.get(
        "/api/v1/platform/audit?action=sessions_revoked&page=2", headers=headers
    ).json()
    assert (
        first["total"] == second["total"] == 23
        and len(first["items"]) == 20
        and len(second["items"]) == 3
    )
    assert not {item["id"] for item in first["items"]} & {item["id"] for item in second["items"]}
    overview = client.get("/api/v1/platform/overview", headers=headers).json()
    assert overview["companies"] == 2 and overview["active_platform_accounts"] == 1
    assert not any(key in overview for key in ("sales", "cash", "receivables"))
    with db_factory() as db:
        assert (
            db.scalar(
                select(func.count()).select_from(Membership).where(Membership.user_id == user_id)
            )
            == 0
        )


@pytest.mark.integration
def test_concurrent_demotions_preserve_last_global_administrator(db_factory):
    with db_factory() as db:
        if db.get_bind().dialect.name != "postgresql":
            pytest.skip("Requiere bloqueo transaccional PostgreSQL")
    users = [provision(db_factory), provision(db_factory, "second@example.com")]

    def demote(user_id: UUID) -> int:
        with db_factory() as db:
            try:
                set_access(
                    db,
                    user_id,
                    AccessUpdate(
                        role="auditor", is_active=True, reason="Cambio concurrente documentado"
                    ),
                    actor=None,
                )
                db.commit()
                return 200
            except HTTPException as exc:
                db.rollback()
                return exc.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(demote, users)) == [200, 409]
    with db_factory() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(PlatformAccess)
                .where(PlatformAccess.role == "administrator", PlatformAccess.is_active.is_(True))
            )
            == 1
        )
