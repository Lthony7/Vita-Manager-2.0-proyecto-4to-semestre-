from datetime import UTC, datetime
from decimal import Decimal

import pytest
from fastapi import HTTPException

from app.db.models import Client, InventoryMovement, Product, SaleInvoice, SaleLine
from app.modules.identity.context import TenantContext
from app.modules.reports.dashboard import build_overview
from app.modules.reports.router import dashboard_overview, dashboard_summary


def test_overview_scopes_sales_and_stock_to_authorized_branch(db_factory, identity_data):
    ids = identity_data
    with db_factory() as db:
        client = Client(company_id=ids["company_a"], full_name="Cliente")
        available = Product(
            company_id=ids["company_a"],
            name="Con stock",
            sale_price=Decimal("15"),
            minimum_stock=Decimal("10"),
        )
        low = Product(
            company_id=ids["company_a"],
            name="Por reponer",
            sale_price=Decimal("15"),
            minimum_stock=Decimal("10"),
        )
        out = Product(
            company_id=ids["company_a"],
            name="Agotado",
            sale_price=Decimal("15"),
            minimum_stock=Decimal("10"),
        )
        hidden = Product(
            company_id=ids["company_a"],
            name="Otra sucursal",
            sale_price=Decimal("15"),
            minimum_stock=Decimal("10"),
        )
        db.add_all([client, available, low, out, hidden])
        db.flush()
        for product, branch, quantity in [
            (available, ids["branch_a"], "20"),
            (low, ids["branch_a"], "5"),
            (hidden, ids["branch_a_hidden"], "2"),
        ]:
            db.add(
                InventoryMovement(
                    company_id=ids["company_a"],
                    branch_id=branch,
                    product_id=product.id,
                    user_id=ids["user_id"],
                    movement_type="entry",
                    quantity_delta=Decimal(quantity),
                    reason="Prueba",
                )
            )
        sale = SaleInvoice(
            company_id=ids["company_a"],
            branch_id=ids["branch_a"],
            client_id=client.id,
            user_id=ids["user_id"],
            code="TEST-1",
            subtotal=Decimal("30"),
            total=Decimal("30"),
            created_at=datetime(2026, 12, 4, 15, tzinfo=UTC),
        )
        db.add(sale)
        db.flush()
        db.add(
            SaleLine(
                company_id=ids["company_a"],
                invoice_id=sale.id,
                product_id=available.id,
                product_name=available.name,
                quantity=Decimal("2"),
                unit_cost=Decimal("10"),
                unit_price=Decimal("15"),
                line_total=Decimal("30"),
            )
        )
        hidden_sale = SaleInvoice(
            company_id=ids["company_a"],
            branch_id=ids["branch_a_hidden"],
            client_id=client.id,
            user_id=ids["user_id"],
            code="TEST-HIDDEN",
            subtotal=Decimal("999"),
            total=Decimal("999"),
            created_at=datetime(2026, 12, 4, 15, tzinfo=UTC),
        )
        db.add(hidden_sale)
        db.flush()
        db.add(
            SaleLine(
                company_id=ids["company_a"],
                invoice_id=hidden_sale.id,
                product_id=hidden.id,
                product_name=hidden.name,
                quantity=Decimal("1"),
                unit_cost=Decimal("1"),
                unit_price=Decimal("999"),
                line_total=Decimal("999"),
            )
        )
        db.commit()
        context = TenantContext(
            user_id=ids["user_id"],
            membership_id=ids["membership_a"],
            company_id=ids["company_a"],
            company_name="Comercio Norte",
            branch_ids=frozenset({ids["branch_a"]}),
            role_codes=frozenset(),
            permissions=frozenset({"reports:read"}),
        )
        overview = build_overview(db, context, None, 7, datetime(2026, 12, 4, 20, tzinfo=UTC))
        assert overview.sales_total == Decimal("30")
        assert overview.gross_margin_total == Decimal("10")
        assert overview.series[-1].sales == Decimal("30")
        assert overview.stock_counts.available == 1
        assert overview.stock_counts.low == 1
        assert overview.stock_counts.out == 2
        assert {alert.branch_id for alert in overview.stock_alerts} == {ids["branch_a"]}
        assert {branch.id for branch in overview.branches} == {ids["branch_a"]}
        with pytest.raises(HTTPException) as denied:
            dashboard_overview(days=7, branch_id=ids["branch_a_hidden"], context=context, db=db)
        assert denied.value.status_code == 403
        with pytest.raises(HTTPException) as denied_summary:
            dashboard_summary(branch_id=ids["branch_b"], context=context, db=db)
        assert denied_summary.value.status_code == 403

        sale_without_cost = SaleInvoice(
            company_id=ids["company_a"],
            branch_id=ids["branch_a"],
            client_id=client.id,
            user_id=ids["user_id"],
            code="TEST-2",
            subtotal=Decimal("15"),
            total=Decimal("15"),
            created_at=datetime(2026, 12, 4, 16, tzinfo=UTC),
        )
        db.add(sale_without_cost)
        db.flush()
        db.add(
            SaleLine(
                company_id=ids["company_a"],
                invoice_id=sale_without_cost.id,
                product_id=low.id,
                product_name=low.name,
                quantity=Decimal("1"),
                unit_cost=None,
                unit_price=Decimal("15"),
                line_total=Decimal("15"),
            )
        )
        db.commit()
        unknown = build_overview(db, context, None, 7, datetime(2026, 12, 4, 20, tzinfo=UTC))
        assert unknown.sales_total == Decimal("45")
        assert unknown.gross_margin_total is None
        assert unknown.series[-1].gross_margin is None
