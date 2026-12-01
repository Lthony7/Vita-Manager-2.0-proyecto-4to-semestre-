from uuid import UUID, uuid4

from app.core.security import create_access_token
from app.db.models import InventoryMovement


def _headers(user_id, membership_id, settings):
    token, _ = create_access_token(user_id=user_id, membership_id=membership_id, settings=settings)
    return {"Authorization": f"Bearer {token}"}


def test_catalog_and_inventory_kardex_use_company_and_branch_scope(
    client, identity_data, settings
) -> None:
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    category_response = client.post(
        "/api/v1/categories", headers=headers, json={"name": "  Bebidas  "}
    )
    assert category_response.status_code == 201
    category = category_response.json()

    supplier_response = client.post(
        "/api/v1/suppliers",
        headers=headers,
        json={"name": "Distribuidora Central", "tax_id": "1791234567001"},
    )
    assert supplier_response.status_code == 201
    supplier = supplier_response.json()

    product_response = client.post(
        "/api/v1/products",
        headers=headers,
        json={
            "name": "Agua 500 ml",
            "sku": "AGUA-500",
            "category_id": category["id"],
            "supplier_id": supplier["id"],
            "unit": "Unidad",
            "sale_price": "0.65",
            "cost_price": "0.31",
            "minimum_stock": 4,
        },
    )
    assert product_response.status_code == 201
    product = product_response.json()
    assert product["stock"] == 0
    assert product["sale_price"] == "0.65"

    movement_response = client.post(
        f"/api/v1/products/{product['id']}/movements",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "branch_id": str(identity_data["branch_a"]),
            "movement_type": "entry",
            "quantity_delta": 8,
            "reason": "Recepción de compra",
        },
    )
    assert movement_response.status_code == 201
    assert client.get("/api/v1/products", headers=headers).json()[0]["stock"] == 8

    insufficient = client.post(
        f"/api/v1/products/{product['id']}/movements",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "branch_id": str(identity_data["branch_a"]),
            "movement_type": "exit",
            "quantity_delta": -9,
            "reason": "Corrección de inventario",
        },
    )
    assert insufficient.status_code == 409
    assert (
        client.get(
            "/api/v1/products/{product_id}/movements".format(product_id=product["id"]),
            headers=headers,
        ).json()[0]["quantity_delta"]
        == 8
    )


def test_catalog_rejects_category_from_another_company(client, identity_data, settings) -> None:
    owner_a = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    owner_b = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    category = client.post("/api/v1/categories", headers=owner_a, json={"name": "Bebidas"})
    response = client.post(
        "/api/v1/products",
        headers=owner_b,
        json={"name": "Producto ajeno", "sale_price": "1.25", "category_id": category.json()["id"]},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_category"


def test_product_stock_and_kardex_hide_unassigned_branches(
    client, identity_data, settings, db_factory
) -> None:
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    product_response = client.post(
        "/api/v1/products",
        headers=headers,
        json={"name": "Artículo restringido", "sale_price": "2.00"},
    )
    assert product_response.status_code == 201
    product_id = product_response.json()["id"]

    with db_factory() as db:
        db.add(
            InventoryMovement(
                company_id=identity_data["company_a"],
                branch_id=identity_data["branch_a_hidden"],
                product_id=UUID(product_id),
                user_id=identity_data["user_id"],
                movement_type="entry",
                quantity_delta=10,
                reason="Movimiento de la otra sucursal",
            )
        )
        db.commit()

    products = client.get("/api/v1/products", headers=headers)
    assert products.status_code == 200
    assert products.json()[0]["stock"] == 0
    movements = client.get(f"/api/v1/products/{product_id}/movements", headers=headers)
    assert movements.status_code == 200
    assert movements.json() == []
