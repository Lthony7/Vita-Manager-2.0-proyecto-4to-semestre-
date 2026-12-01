from uuid import UUID

import pytest
from sqlalchemy import func, select
from test_sales_cash_api import _headers
from test_stabilization import commercial  # noqa: F401

from app.db.models import AuditEvent, Client, Supplier


@pytest.mark.parametrize("kind,name_field", [("clients", "full_name"), ("suppliers", "name")])
def test_partner_states_and_audit_are_tenant_scoped(
    client, settings, identity_data, db_factory, kind, name_field
):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    other = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    created = client.post(f"/api/v1/{kind}", headers=headers, json={name_field: "Contacto inicial"})
    assert created.status_code == 201, created.text
    path = f"/api/v1/{kind}/{created.json()['id']}"
    assert (
        client.put(path, headers=headers, json={name_field: "Contacto actualizado"}).status_code
        == 200
    )
    assert client.delete(path, headers=headers).status_code == 204
    inactive = client.get(f"/api/v1/{kind}?state=inactive", headers=headers).json()
    items = inactive["items"] if kind == "clients" else inactive
    assert [item["id"] for item in items] == [created.json()["id"]]
    for endpoint in ("audit", "history"):
        assert client.get(path + "/" + endpoint, headers=other).status_code == 404
    assert client.patch(path + "/state", headers=other, json={"is_active": True}).status_code == 404
    assert (
        client.patch(path + "/state", headers=headers, json={"is_active": True}).status_code == 200
    )
    assert (
        client.patch(path + "/state", headers=headers, json={"is_active": True}).status_code == 200
    )
    audit = client.get(path + "/audit", headers=headers).json()
    assert audit["total"] == 4
    with db_factory() as db:
        assert (
            db.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(AuditEvent.entity_id == UUID(created.json()["id"]))
            )
            == 4
        )
        model = Client if kind == "clients" else Supplier
        assert db.get(model, UUID(created.json()["id"])).is_active


def test_supplier_pagination_does_not_hide_records(client, identity_data, settings, db_factory):
    with db_factory() as db:
        db.add_all(
            Supplier(company_id=identity_data["company_a"], name=f"Proveedor {i:02d}")
            for i in range(25)
        )
        db.commit()
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    first = client.get("/api/v1/suppliers?page=1", headers=headers).json()
    second = client.get("/api/v1/suppliers?page=2", headers=headers).json()
    assert len(first) == 20 and len(second) == 5
    assert not {x["id"] for x in first}.intersection(x["id"] for x in second)


def test_history_filters_documents_by_authorized_branch(
    client,
    identity_data,
    settings,
    commercial,  # noqa: F811
    db_factory,
):
    from sqlalchemy import delete

    from app.db.models import MembershipBranch

    headers, operations = commercial
    partner_id = operations["sale"][1]["client_id"]
    path = f"/api/v1/clients/{partner_id}/history"
    assert client.get(path, headers=headers).json()["total"] == 1
    with db_factory() as db:
        db.execute(
            delete(MembershipBranch).where(
                MembershipBranch.membership_id == identity_data["membership_a"]
            )
        )
        db.commit()
    assert client.get(path, headers=headers).json()["total"] == 0
