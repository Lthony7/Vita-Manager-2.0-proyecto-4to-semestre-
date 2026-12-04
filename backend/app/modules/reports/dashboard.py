"""Resumen operativo con series y alertas limitadas al comercio y sus sucursales."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Branch, InventoryMovement, InventoryPosition, Product, Supplier
from app.modules.identity.context import TenantContext
from app.modules.reports.commercial import BUSINESS_TIMEZONE, report_query


class TrendPoint(BaseModel):
    date: date
    sales: Decimal
    gross_margin: Decimal | None


class DashboardBranch(BaseModel):
    id: UUID
    name: str


class StockCounts(BaseModel):
    available: int = 0
    low: int = 0
    out: int = 0


class StockAlert(BaseModel):
    product_id: UUID
    product_name: str
    sku: str | None
    unit: str
    branch_id: UUID
    branch_name: str
    quantity: Decimal
    minimum: Decimal
    status: Literal["low", "out"]
    supplier_id: UUID | None
    supplier_name: str | None


class DashboardOverview(BaseModel):
    period_days: Literal[7, 30]
    branch_id: UUID | None
    branches: list[DashboardBranch]
    sales_total: Decimal
    gross_margin_total: Decimal | None
    series: list[TrendPoint]
    stock_counts: StockCounts
    stock_alerts: list[StockAlert]


def build_overview(
    db: Session,
    context: TenantContext,
    branch_id: UUID | None,
    days: Literal[7, 30],
    now: datetime,
) -> DashboardOverview:
    today = now.astimezone(BUSINESS_TIMEZONE).date()
    first_day = today - timedelta(days=days - 1)
    branches = db.scalars(
        select(Branch)
        .where(Branch.company_id == context.company_id, Branch.id.in_(context.branch_ids))
        .order_by(Branch.name, Branch.id)
    ).all()
    selected_branches = [
        branch.id for branch in branches if branch_id is None or branch.id == branch_id
    ]

    points = [
        TrendPoint(
            date=first_day + timedelta(days=index), sales=Decimal(0), gross_margin=Decimal(0)
        )
        for index in range(days)
    ]
    by_day = {point.date: point for point in points}
    query, _, _, _ = report_query("margins", context, selected_branches, first_day, today)
    for row in db.execute(query.order_by(None).execution_options(stream_results=True)).mappings():
        moment = row["date"]
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        point = by_day.get(moment.astimezone(BUSINESS_TIMEZONE).date())
        if point is None:
            continue
        point.sales += Decimal(str(row["net_total"]))
        if row["gross_margin"] is None:
            point.gross_margin = None
        elif point.gross_margin is not None:
            point.gross_margin += Decimal(str(row["gross_margin"]))

    stock = (
        select(func.coalesce(func.sum(InventoryMovement.quantity_delta), 0))
        .where(
            InventoryMovement.company_id == context.company_id,
            InventoryMovement.product_id == Product.id,
            InventoryMovement.branch_id == Branch.id,
        )
        .correlate(Product, Branch)
        .scalar_subquery()
    )
    minimum = func.coalesce(InventoryPosition.minimum_stock, Product.minimum_stock)
    stock_query = (
        select(Product, Branch, Supplier, stock.label("quantity"), minimum.label("minimum"))
        .join(Branch, Branch.company_id == Product.company_id)
        .outerjoin(
            InventoryPosition,
            (InventoryPosition.company_id == Product.company_id)
            & (InventoryPosition.product_id == Product.id)
            & (InventoryPosition.branch_id == Branch.id),
        )
        .outerjoin(
            Supplier,
            (Supplier.id == Product.supplier_id) & (Supplier.company_id == Product.company_id),
        )
        .where(
            Product.company_id == context.company_id,
            Product.is_active.is_(True),
            Branch.id.in_(selected_branches),
        )
        .order_by(Product.name, Product.id, Branch.name, Branch.id)
    )
    counts = StockCounts()
    alerts: list[StockAlert] = []
    for product, branch, supplier, quantity_value, minimum_value in db.execute(stock_query):
        quantity = Decimal(str(quantity_value))
        threshold = Decimal(str(minimum_value))
        if quantity <= 0:
            status = "out"
            counts.out += 1
        elif threshold > 0 and quantity <= threshold:
            status = "low"
            counts.low += 1
        else:
            counts.available += 1
            continue
        alerts.append(
            StockAlert(
                product_id=product.id,
                product_name=product.name,
                sku=product.sku,
                unit=product.unit,
                branch_id=branch.id,
                branch_name=branch.name,
                quantity=quantity,
                minimum=threshold,
                status=status,
                supplier_id=supplier.id if supplier else None,
                supplier_name=supplier.name if supplier else None,
            )
        )
    alerts.sort(key=lambda item: (item.status != "out", item.quantity, item.product_name))
    margin_known = all(point.gross_margin is not None for point in points)
    return DashboardOverview(
        period_days=days,
        branch_id=branch_id,
        branches=[DashboardBranch(id=branch.id, name=branch.name) for branch in branches],
        sales_total=sum((point.sales for point in points), Decimal(0)),
        gross_margin_total=(
            sum((point.gross_margin or Decimal(0) for point in points), Decimal(0))
            if margin_known
            else None
        ),
        series=points,
        stock_counts=counts,
        stock_alerts=alerts[:10],
    )
