from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from test_sales_cash_api import _headers

from app.db.models import InventoryMovement, InventoryPosition, SaleLine


@pytest.mark.integration
def test_concurrent_fractional_sales_preserve_stock_and_valuation(
    client, settings, identity_data, db_factory
):
    with db_factory() as db:
        if db.get_bind().dialect.name != "postgresql":
            pytest.skip("Requiere PostgreSQL local")
    headers, product, _, customer = setup_catalog(client, identity_data, settings)
    branch = str(identity_data["branch_a"])
    path = f"/api/v1/products/{product['id']}"
    assert (
        client.post(
            path + "/movements",
            headers={**headers, "Idempotency-Key": "fractional-initial"},
            json={
                "branch_id": branch,
                "movement_type": "entry",
                "quantity_delta": 1,
                "unit_cost": "3.50",
                "reason": "Entrada documentada",
            },
        ).status_code
        == 201
    )

    def sell(index):
        return client.post(
            "/api/v1/sales",
            headers={**headers, "Idempotency-Key": f"fractional-sale-{index}"},
            json={
                "branch_id": branch,
                "client_id": customer["id"],
                "lines": [{"product_id": product["id"], "quantity": "0.750"}],
            },
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(sell, range(2)))
    assert sorted(item.status_code for item in results) == [201, 409]
    stock = client.get(path + "/stock", headers=headers).json()[0]
    assert stock["quantity"] == 0.25 and stock["inventory_value"] == "0.88"
    assert Decimal(stock["average_cost"]) == Decimal("3.50")


def setup_catalog(client, identity_data, settings, *, fractional=True):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    product = client.post(
        "/api/v1/products",
        headers=headers,
        json={
            "name": "Producto pesado",
            "unit": "Kg",
            "sale_price": "8.00",
            "allow_fractional": fractional,
        },
    ).json()
    supplier = client.post("/api/v1/suppliers", headers=headers, json={"name": "Proveedor"}).json()
    customer = client.post("/api/v1/clients", headers=headers, json={"full_name": "Cliente"}).json()
    return headers, product, supplier, customer


def test_fractional_purchases_average_cost_and_sale_snapshot(
    client, settings, identity_data, db_factory
):
    headers, product, supplier, customer = setup_catalog(client, identity_data, settings)
    branch = str(identity_data["branch_a"])
    for quantity, cost in [("1.500", "2.00"), ("0.500", "6.00")]:
        payload = {
            "branch_id": branch,
            "supplier_id": supplier["id"],
            "lines": [{"product_id": product["id"], "quantity": quantity, "unit_cost": cost}],
        }
        request_headers = {**headers, "Idempotency-Key": str(uuid4())}
        created = client.post("/api/v1/purchases", headers=request_headers, json=payload)
        assert created.status_code == 201, created.text
        assert (
            client.post("/api/v1/purchases", headers=request_headers, json=payload).json()["id"]
            == created.json()["id"]
        )
    path = f"/api/v1/products/{product['id']}"
    stock = client.get(path + "/stock", headers=headers).json()[0]
    assert stock["quantity"] == 2 and Decimal(stock["average_cost"]) == Decimal("3")
    assert stock["inventory_value"] == "6.00"
    sale = client.post(
        "/api/v1/sales",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "branch_id": branch,
            "client_id": customer["id"],
            "lines": [{"product_id": product["id"], "quantity": "0.750"}],
        },
    )
    assert sale.status_code == 201, sale.text
    assert sale.json()["total"] == "6.00"
    assert sale.json()["lines"][0]["quantity"] == 0.75
    assert Decimal(sale.json()["lines"][0]["unit_cost"]) == Decimal("3")
    assert client.get(path + "/stock", headers=headers).json()[0]["quantity"] == 1.25
    with db_factory() as db:
        assert db.scalar(
            select(SaleLine.unit_cost).where(SaleLine.invoice_id == UUID(sale.json()["id"]))
        ) == Decimal("3")
        assert (
            len(
                db.scalars(
                    select(InventoryMovement).where(
                        InventoryMovement.product_id == UUID(product["id"])
                    )
                ).all()
            )
            == 3
        )


def test_missing_historical_cost_is_not_replaced_with_catalog_cost(
    client, settings, identity_data, db_factory
):
    headers, product, supplier, _ = setup_catalog(client, identity_data, settings)
    branch = str(identity_data["branch_a"])
    with db_factory() as db:
        db.add(
            InventoryMovement(
                company_id=identity_data["company_a"],
                branch_id=identity_data["branch_a"],
                product_id=UUID(product["id"]),
                user_id=identity_data["user_id"],
                movement_type="entry",
                quantity_delta=Decimal("2"),
                reason="Historial previo sin costo",
            )
        )
        db.commit()
    purchase = client.post(
        "/api/v1/purchases",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "branch_id": branch,
            "supplier_id": supplier["id"],
            "lines": [{"product_id": product["id"], "quantity": 1, "unit_cost": "9.00"}],
        },
    )
    assert purchase.status_code == 201
    stock = client.get(f"/api/v1/products/{product['id']}/stock", headers=headers).json()[0]
    assert (
        stock["quantity"] == 3
        and stock["average_cost"] is None
        and stock["inventory_value"] is None
    )


@pytest.mark.parametrize("operation", ["manual", "purchase", "sale", "minimum"])
def test_integer_products_reject_fractional_quantities(client, settings, identity_data, operation):
    headers, product, supplier, customer = setup_catalog(
        client, identity_data, settings, fractional=False
    )
    branch = str(identity_data["branch_a"])
    path = f"/api/v1/products/{product['id']}"
    request_headers = {**headers, "Idempotency-Key": str(uuid4())}
    if operation == "manual":
        response = client.post(
            path + "/movements",
            headers=request_headers,
            json={
                "branch_id": branch,
                "movement_type": "entry",
                "quantity_delta": "0.5",
                "reason": "Conteo físico",
            },
        )
    elif operation == "minimum":
        response = client.patch(
            path + "/stock/" + branch, headers=headers, json={"minimum_stock": "0.5"}
        )
    else:
        payload = {
            "branch_id": branch,
            "supplier_id" if operation == "purchase" else "client_id": supplier["id"]
            if operation == "purchase"
            else customer["id"],
            "lines": [
                {
                    "product_id": product["id"],
                    "quantity": "0.5",
                    **({"unit_cost": "2.00"} if operation == "purchase" else {}),
                }
            ],
        }
        response = client.post(
            "/api/v1/purchases" if operation == "purchase" else "/api/v1/sales",
            headers=request_headers,
            json=payload,
        )
    assert response.status_code == 422, response.text
    assert client.get(path + "/stock", headers=headers).json()[0]["quantity"] == 0


def test_minimum_and_kardex_enforce_tenant_branch_and_pagination(
    client, settings, identity_data, db_factory
):
    headers, product, _, _ = setup_catalog(client, identity_data, settings)
    branch = str(identity_data["branch_a"])
    path = f"/api/v1/products/{product['id']}"
    assert (
        client.patch(
            path + "/stock/" + branch, headers=headers, json={"minimum_stock": "2.125"}
        ).status_code
        == 200
    )
    assert client.get(path + "/stock", headers=headers).json()[0]["minimum_stock"] == 2.125
    other = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    assert client.get(path + "/stock", headers=other).status_code == 404
    assert (
        client.get(
            path + f"/movements?branch_id={identity_data['branch_b']}", headers=headers
        ).status_code
        == 403
    )
    assert (
        client.patch(
            path + f"/stock/{identity_data['branch_b']}", headers=headers, json={"minimum_stock": 0}
        ).status_code
        == 403
    )
    with db_factory() as db:
        db.add_all(
            InventoryMovement(
                company_id=identity_data["company_a"],
                branch_id=identity_data["branch_a"],
                product_id=UUID(product["id"]),
                user_id=identity_data["user_id"],
                movement_type="entry",
                quantity_delta=Decimal("0.001"),
                reason=f"Registro histórico {i}",
            )
            for i in range(55)
        )
        db.commit()
    first = client.get(path + "/movements?page=1", headers=headers).json()
    second = client.get(path + "/movements?page=2", headers=headers).json()
    assert len(first) == 50 and len(second) == 5
    assert not {item["id"] for item in first}.intersection(item["id"] for item in second)
    assert (
        client.patch(
            path + "/stock/" + branch, headers=headers, json={"minimum_stock": None}
        ).status_code
        == 200
    )
    with db_factory() as db:
        assert (
            db.get(
                InventoryPosition,
                (identity_data["company_a"], identity_data["branch_a"], UUID(product["id"])),
            ).minimum_stock
            is None
        )
