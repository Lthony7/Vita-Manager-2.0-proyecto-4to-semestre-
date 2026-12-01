from uuid import UUID

from sqlalchemy import delete, select
from test_sales_cash_api import _headers, _ready_sale

from app.db.models import AuditEvent, MembershipRole, Permission, RolePermission


def test_normalized_duplicates_states_and_price_history(
    client, settings, identity_data, db_factory
):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    other = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    category = client.post("/api/v1/categories", headers=headers, json={"name": "Bebidas"})
    assert category.status_code == 201
    assert (
        client.post("/api/v1/categories", headers=headers, json={"name": " bebidas "}).status_code
        == 409
    )
    payload = {"name": "Producto", "sku": "SKU-1", "sale_price": "3.00", "cost_price": "1.00"}
    product = client.post("/api/v1/products", headers=headers, json=payload)
    assert product.status_code == 201
    path = f"/api/v1/products/{product.json()['id']}"
    assert (
        client.post(
            "/api/v1/products", headers=headers, json={**payload, "sku": " sku-1 "}
        ).status_code
        == 409
    )
    assert client.post("/api/v1/products", headers=other, json=payload).status_code == 201
    assert (
        client.put(path, headers=headers, json={**payload, "sale_price": "4.00"}).status_code == 200
    )
    audit = client.get(path + "/audit", headers=headers).json()
    assert audit["total"] == 2
    # SQLite timestamps have second precision; tied events have no chronological ordering.
    updated = next(item for item in audit["items"] if item["action"] == "updated")
    assert updated["details"]["changes"]["sale_price"] == {
        "before": "3.00",
        "after": "4.00",
    }
    assert client.get(path + "/audit", headers=other).status_code == 404
    assert client.delete(path, headers=headers).status_code == 204
    assert (
        client.get("/api/v1/products?state=inactive", headers=headers).json()[0]["id"]
        == product.json()["id"]
    )
    assert (
        client.patch(path + "/state", headers=headers, json={"is_active": True}).status_code == 200
    )
    assert len(client.get("/api/v1/products", headers=headers).json()) == 1
    with db_factory() as db:
        assert (
            len(
                db.scalars(
                    select(AuditEvent).where(AuditEvent.entity_id == UUID(product.json()["id"]))
                ).all()
            )
            == 4
        )


def test_product_can_keep_inactive_relations_but_not_assign_them(client, settings, identity_data):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    other = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    category = client.post(
        "/api/v1/categories", headers=headers, json={"name": "Categoría anterior"}
    ).json()
    supplier = client.post(
        "/api/v1/suppliers", headers=headers, json={"name": "Proveedor anterior"}
    ).json()
    payload = {
        "name": "Producto conservado",
        "sale_price": "3.00",
        "category_id": category["id"],
        "supplier_id": supplier["id"],
    }
    product = client.post("/api/v1/products", headers=headers, json=payload)
    assert product.status_code == 201
    for kind, item in (("categories", category), ("suppliers", supplier)):
        assert (
            client.patch(
                f"/api/v1/{kind}/{item['id']}/state", headers=headers, json={"is_active": False}
            ).status_code
            == 200
        )
    path = f"/api/v1/products/{product.json()['id']}"
    assert (
        client.put(path, headers=headers, json={**payload, "sale_price": "4.00"}).status_code == 200
    )
    assert client.post("/api/v1/products", headers=headers, json=payload).status_code == 422
    foreign = client.post("/api/v1/categories", headers=other, json={"name": "Otra empresa"}).json()
    assert (
        client.put(
            path, headers=headers, json={**payload, "category_id": foreign["id"]}
        ).status_code
        == 422
    )
    assert client.put(path, headers=headers, json={**payload, "name": " a "}).status_code == 422


def test_product_unit_cannot_reinterpret_existing_stock(client, settings, identity_data):
    headers, _, product = _ready_sale(client, identity_data, settings)
    changed = client.put(
        f"/api/v1/products/{product['id']}",
        headers=headers,
        json={"name": product["name"], "sale_price": "2.35", "unit": "Kg"},
    )
    assert changed.status_code == 409
    assert changed.json()["error"]["code"] == "unit_has_history"
    assert client.get("/api/v1/products", headers=headers).json()[0]["stock"] == 8


def test_catalog_reader_cannot_mutate_or_adjust_stock(client, settings, identity_data, db_factory):
    headers, _, product = _ready_sale(client, identity_data, settings)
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
        permission = db.scalar(select(Permission).where(Permission.code == "catalog:read"))
        # SQLite fixtures create metadata, so seed the migration's catalog entry explicitly there.
        if permission is None:
            permission = Permission(code="catalog:read", name="Consultar catálogo")
            db.add(permission)
            db.flush()
        db.add(RolePermission(role_id=identity_data["custom_role"], permission_id=permission.id))
        db.commit()
    for kind in ("products", "suppliers", "categories"):
        assert client.get(f"/api/v1/{kind}", headers=headers).status_code == 200
        assert (
            client.post(
                f"/api/v1/{kind}",
                headers=headers,
                json={
                    "name": "No autorizado",
                    **({"sale_price": "1.00"} if kind == "products" else {}),
                },
            ).status_code
            == 403
        )
    path = f"/api/v1/products/{product['id']}"
    assert client.get(path + "/audit", headers=headers).status_code == 200
    assert (
        client.patch(path + "/state", headers=headers, json={"is_active": False}).status_code == 403
    )
    assert client.delete(path, headers=headers).status_code == 403
    assert (
        client.post(
            path + "/movements",
            headers={**headers, "Idempotency-Key": "forbidden-stock"},
            json={
                "branch_id": str(identity_data["branch_a"]),
                "movement_type": "entry",
                "quantity_delta": 1,
                "reason": "No permitido",
            },
        ).status_code
        == 403
    )
