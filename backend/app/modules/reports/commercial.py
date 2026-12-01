import csv
import io
from collections.abc import Iterator
from datetime import UTC, date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Branch,
    CashMovement,
    CashSession,
    Client,
    CommercialReturn,
    CommercialReturnLine,
    DocumentRefund,
    Expense,
    InventoryMovement,
    InventoryPosition,
    Product,
    Purchase,
    PurchasePayment,
    SaleInvoice,
    SaleLine,
    SalePayment,
    Supplier,
)
from app.db.session import get_db
from app.modules.identity.context import (
    TenantContext,
    get_current_tenant_context,
    require_permission,
)

router = APIRouter(prefix="/reports", tags=["Reportes comerciales"])
ReportKind = Literal[
    "sales",
    "purchases",
    "inventory",
    "expenses",
    "margins",
    "receivables",
    "payables",
    "cash",
    "branches",
]
BUSINESS_TIMEZONE = timezone(timedelta(hours=-5))


def balance_expressions(kind: str, company_id: UUID) -> dict[str, Any]:
    model: Any = SaleInvoice if kind == "sales" else Purchase
    payments: Any = SalePayment if kind == "sales" else PurchasePayment
    payment_key = SalePayment.invoice_id if kind == "sales" else PurchasePayment.purchase_id
    return_key = CommercialReturn.sale_id if kind == "sales" else CommercialReturn.purchase_id
    refund_key = DocumentRefund.sale_id if kind == "sales" else DocumentRefund.purchase_id
    paid = (
        select(func.coalesce(func.sum(payments.amount), 0))
        .where(payments.company_id == company_id, payment_key == model.id)
        .correlate(model)
        .scalar_subquery()
    )
    returned = (
        select(func.coalesce(func.sum(CommercialReturn.amount), 0))
        .where(CommercialReturn.company_id == company_id, return_key == model.id)
        .correlate(model)
        .scalar_subquery()
    )
    refunded = (
        select(func.coalesce(func.sum(DocumentRefund.amount), 0))
        .where(DocumentRefund.company_id == company_id, refund_key == model.id)
        .correlate(model)
        .scalar_subquery()
    )
    net = model.total - returned
    difference = net - paid + refunded
    return {
        "returned": returned,
        "refunded": refunded,
        "paid": paid,
        "net": net,
        "balance": case((difference > 0, difference), else_=0),
        "credit": case((difference < 0, -difference), else_=0),
    }


def report_query(
    report: ReportKind,
    context: TenantContext,
    branches: list[UUID],
    date_from: date | None,
    date_to: date | None,
) -> tuple[Any, list[dict[str, str]], list[str], str]:
    columns: list[dict[str, str]] = []

    def column(key: str, label: str, kind: str = "text") -> None:
        columns.append({"key": key, "label": label, "type": kind})

    def scope(model: Any) -> list[Any]:
        predicates = [model.company_id == context.company_id, model.branch_id.in_(branches)]
        if date_from:
            predicates.append(
                model.created_at
                >= datetime.combine(date_from, time.min, tzinfo=BUSINESS_TIMEZONE).astimezone(UTC)
            )
        if date_to:
            predicates.append(
                model.created_at
                < datetime.combine(
                    date_to + timedelta(days=1), time.min, tzinfo=BUSINESS_TIMEZONE
                ).astimezone(UTC)
            )
        return predicates

    if report == "branches":
        sales_query, _, _, _ = report_query("margins", context, branches, date_from, date_to)
        purchase_query, _, _, _ = report_query("purchases", context, branches, date_from, date_to)
        expense_query, _, _, _ = report_query("expenses", context, branches, date_from, date_to)
        sales_rows = sales_query.order_by(None).subquery()
        purchase_rows = purchase_query.order_by(None).subquery()
        expense_rows = expense_query.order_by(None).subquery()

        def total(rows: Any, key: str) -> Any:
            return (
                select(func.coalesce(func.sum(rows.c[key]), 0))
                .where(rows.c.branch_id == Branch.id)
                .correlate(Branch)
                .scalar_subquery()
            )

        unknown = (
            select(func.count())
            .select_from(sales_rows)
            .where(sales_rows.c.branch_id == Branch.id, sales_rows.c.gross_margin.is_(None))
            .correlate(Branch)
            .scalar_subquery()
        )
        margin = case((unknown > 0, None), else_=total(sales_rows, "gross_margin"))
        expenses = total(expense_rows, "net_total")
        statement = (
            select(
                Branch.id.label("id"),
                Branch.name.label("branch"),
                total(sales_rows, "net_total").label("sales"),
                total(purchase_rows, "net_total").label("purchases"),
                expenses.label("expenses"),
                margin.label("gross_margin"),
                (margin - expenses).label("operating_result"),
            )
            .where(Branch.company_id == context.company_id, Branch.id.in_(branches))
            .order_by(Branch.name, Branch.id)
        )
        for key, label, typ in [
            ("branch", "Sucursal", "text"),
            ("sales", "Ventas netas", "money"),
            ("purchases", "Compras netas", "money"),
            ("expenses", "Gastos vigentes", "money"),
            ("gross_margin", "Margen bruto", "money"),
            ("operating_result", "Resultado operativo estimado", "money"),
        ]:
            column(key, label, typ)
        return (
            statement,
            columns,
            ["sales", "purchases", "expenses", "gross_margin", "operating_result"],
            "Documentos del intervalo ajustados a su estado actual. Resultado "
            "estimado = margen bruto menos gastos; no incluye impuestos, "
            "depreciación ni diferencias de valoración de devoluciones a "
            "proveedores. No es un estado contable fiscal.",
        )
    if report in {"sales", "purchases", "margins", "receivables", "payables"}:
        sales = report in {"sales", "margins", "receivables"}
        model: Any = SaleInvoice if sales else Purchase
        partner: Any = Client if sales else Supplier
        name = Client.full_name if sales else Supplier.name
        partner_id = SaleInvoice.client_id if sales else Purchase.supplier_id
        balances = balance_expressions("sales" if sales else "purchases", context.company_id)
        statement = (
            select(
                model.id.label("id"),
                model.branch_id.label("branch_id"),
                model.code.label("document"),
                model.created_at.label("date"),
                Branch.name.label("branch"),
                name.label("partner"),
                model.total.label("original_total"),
                balances["returned"].label("returned"),
                balances["net"].label("net_total"),
                balances["paid"].label("paid"),
                balances["refunded"].label("refunded"),
                balances["balance"].label("balance_due"),
                balances["credit"].label("credit_balance"),
                model.due_date.label("due_date"),
                model.status.label("status"),
            )
            .join(Branch, (Branch.id == model.branch_id) & (Branch.company_id == model.company_id))
            .join(partner, (partner.id == partner_id) & (partner.company_id == model.company_id))
            .where(*scope(model))
        )
        for key, label, typ in [
            ("document", "Documento", "text"),
            ("date", "Emisión", "datetime"),
            ("branch", "Sucursal", "text"),
            ("partner", "Cliente" if sales else "Proveedor", "text"),
            ("original_total", "Original", "money"),
            ("returned", "Devuelto", "money"),
            ("net_total", "Neto actual", "money"),
            ("paid", "Pagado", "money"),
            ("refunded", "Reembolsado", "money"),
            ("balance_due", "Por cobrar" if sales else "Por pagar", "money"),
            ("credit_balance", "Saldo a favor", "money"),
            ("due_date", "Vencimiento", "date"),
            ("status", "Estado", "status"),
        ]:
            column(key, label, typ)
        totals = [
            "original_total",
            "returned",
            "net_total",
            "paid",
            "refunded",
            "balance_due",
            "credit_balance",
        ]
        if report in {"receivables", "payables"}:
            statement = statement.where((balances["balance"] > 0) | (balances["credit"] > 0))
            overdue = case(
                (
                    (model.due_date < datetime.now(BUSINESS_TIMEZONE).date())
                    & (balances["balance"] > 0),
                    balances["balance"],
                ),
                else_=0,
            )
            statement = statement.add_columns(overdue.label("overdue"))
            column("overdue", "Saldo vencido", "money")
            totals.append("overdue")
        if report == "margins":
            returned_qty = (
                select(func.coalesce(func.sum(CommercialReturnLine.quantity), 0))
                .where(
                    CommercialReturnLine.company_id == context.company_id,
                    CommercialReturnLine.sale_line_id == SaleLine.id,
                )
                .correlate(SaleLine)
                .scalar_subquery()
            )
            remaining = SaleLine.quantity - returned_qty
            unknown = (
                select(
                    func.coalesce(
                        func.sum(
                            case(((remaining > 0) & SaleLine.unit_cost.is_(None), 1), else_=0)
                        ),
                        0,
                    )
                )
                .where(
                    SaleLine.company_id == context.company_id, SaleLine.invoice_id == SaleInvoice.id
                )
                .correlate(SaleInvoice)
                .scalar_subquery()
            )
            cost = (
                select(func.coalesce(func.sum(remaining * SaleLine.unit_cost), 0))
                .where(
                    SaleLine.company_id == context.company_id, SaleLine.invoice_id == SaleInvoice.id
                )
                .correlate(SaleInvoice)
                .scalar_subquery()
            )
            statement = statement.add_columns(
                case((unknown > 0, None), else_=cost).label("cost"),
                case((unknown > 0, None), else_=balances["net"] - cost).label("gross_margin"),
                unknown.label("unknown_cost_lines"),
            )
            column("cost", "Costo de unidades netas", "money")
            column("gross_margin", "Margen bruto", "money")
            column("unknown_cost_lines", "Líneas sin costo", "quantity")
            totals.extend(["cost", "gross_margin", "unknown_cost_lines"])
        return (
            statement.order_by(model.created_at.desc(), model.id),
            columns,
            totals,
            "Documentos emitidos en el intervalo; saldos y devoluciones "
            "acumulados al momento de consultar. Margen bruto sin gastos ni "
            "impuestos; desconocido si falta costo histórico.",
        )
    if report == "inventory":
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
        value = case((stock == 0, 0), else_=stock * InventoryPosition.average_cost)
        statement = (
            select(
                Product.id.label("id"),
                Product.name.label("product"),
                Product.sku.label("sku"),
                Product.unit.label("unit"),
                Branch.name.label("branch"),
                stock.label("quantity"),
                minimum.label("minimum"),
                InventoryPosition.average_cost.label("average_cost"),
                value.label("inventory_value"),
                case(((minimum > 0) & (stock <= minimum), "Sí"), else_="No").label("low_stock"),
            )
            .join(Branch, Branch.company_id == Product.company_id)
            .outerjoin(
                InventoryPosition,
                (InventoryPosition.company_id == Product.company_id)
                & (InventoryPosition.product_id == Product.id)
                & (InventoryPosition.branch_id == Branch.id),
            )
            .where(Product.company_id == context.company_id, Branch.id.in_(branches))
            .order_by(Product.name, Product.id, Branch.id)
        )
        for key, label, typ in [
            ("product", "Producto", "text"),
            ("sku", "Código", "text"),
            ("unit", "Unidad", "text"),
            ("branch", "Sucursal", "text"),
            ("quantity", "Existencias", "quantity"),
            ("minimum", "Mínimo", "quantity"),
            ("average_cost", "Costo promedio", "decimal"),
            ("inventory_value", "Valor inventario", "money"),
            ("low_stock", "Stock bajo", "text"),
        ]:
            column(key, label, typ)
        return (
            statement,
            columns,
            ["inventory_value"],
            "Existencias actuales por sucursal. Las fechas no generan un "
            "inventario histórico. El valor es desconocido cuando falta "
            "evidencia de costo; no se suman cantidades de unidades distintas.",
        )
    if report == "expenses":
        statement = (
            select(
                Expense.id.label("id"),
                Expense.branch_id.label("branch_id"),
                Expense.created_at.label("date"),
                Branch.name.label("branch"),
                Expense.category.label("category"),
                Expense.description.label("description"),
                Expense.amount.label("original_total"),
                case((Expense.status == "void", 0), else_=Expense.amount).label("net_total"),
                Expense.status.label("status"),
                Expense.payment_method.label("method"),
            )
            .join(
                Branch, (Branch.id == Expense.branch_id) & (Branch.company_id == Expense.company_id)
            )
            .where(*scope(Expense))
            .order_by(Expense.created_at.desc(), Expense.id)
        )
        for key, label, typ in [
            ("date", "Registro", "datetime"),
            ("branch", "Sucursal", "text"),
            ("category", "Categoría", "text"),
            ("description", "Descripción", "text"),
            ("original_total", "Original", "money"),
            ("net_total", "Vigente", "money"),
            ("status", "Estado", "status"),
            ("method", "Método", "method"),
        ]:
            column(key, label, typ)
        return (
            statement,
            columns,
            ["original_total", "net_total"],
            "Gastos registrados en el intervalo y su estado actual; anulaciones "
            "conservadas. El movimiento compensatorio puede estar en otra "
            "sesión de caja.",
        )
    delta = (
        select(
            func.coalesce(
                func.sum(
                    case(
                        (CashMovement.movement_type == "income", CashMovement.amount),
                        else_=-CashMovement.amount,
                    )
                ),
                0,
            )
        )
        .where(
            CashMovement.company_id == context.company_id,
            CashMovement.session_id == CashSession.id,
            CashMovement.affects_cash.is_(True),
        )
        .correlate(CashSession)
        .scalar_subquery()
    )
    expected = case(
        (CashSession.status == "open", CashSession.opening_cash + delta),
        else_=CashSession.expected_cash,
    )
    conditions = [CashSession.company_id == context.company_id, CashSession.branch_id.in_(branches)]
    if date_from:
        conditions.append(
            CashSession.opened_at
            >= datetime.combine(date_from, time.min, tzinfo=BUSINESS_TIMEZONE).astimezone(UTC)
        )
    if date_to:
        conditions.append(
            CashSession.opened_at
            < datetime.combine(
                date_to + timedelta(days=1), time.min, tzinfo=BUSINESS_TIMEZONE
            ).astimezone(UTC)
        )
    statement = (
        select(
            CashSession.id.label("id"),
            Branch.name.label("branch"),
            CashSession.opened_at.label("date"),
            CashSession.closed_at.label("closed_at"),
            CashSession.status.label("status"),
            CashSession.opening_cash.label("opening"),
            expected.label("expected"),
            CashSession.counted_cash.label("counted"),
            (CashSession.counted_cash - expected).label("difference"),
            CashSession.closing_note.label("note"),
        )
        .join(
            Branch,
            (Branch.id == CashSession.branch_id) & (Branch.company_id == CashSession.company_id),
        )
        .where(*conditions)
        .order_by(CashSession.opened_at.desc(), CashSession.id)
    )
    for key, label, typ in [
        ("branch", "Sucursal", "text"),
        ("date", "Apertura", "datetime"),
        ("closed_at", "Cierre", "datetime"),
        ("status", "Estado", "status"),
        ("opening", "Fondo inicial", "money"),
        ("expected", "Esperado", "money"),
        ("counted", "Contado", "money"),
        ("difference", "Diferencia", "money"),
        ("note", "Explicación", "text"),
    ]:
        column(key, label, typ)
    return (
        statement,
        columns,
        ["difference"],
        "Sesiones abiertas en el intervalo. Los cierres son inmutables. No se "
        "suman fondos de apertura/cierre porque pueden reutilizar el mismo "
        "efectivo.",
    )


@router.get("/{report}", response_model=None)
def commercial_report(
    report: ReportKind,
    export: bool = False,
    branch_id: UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = Query(1, ge=1),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> Any:
    require_permission("reports:read")(context)
    if branch_id is not None and branch_id not in context.branch_ids:
        raise HTTPException(
            403,
            detail={"code": "branch_access_denied", "message": "No tienes acceso a esa sucursal."},
        )
    if date_from and date_to and date_from > date_to:
        raise HTTPException(
            422,
            detail={
                "code": "invalid_dates",
                "message": "La fecha inicial debe ser anterior a la final.",
            },
        )
    if date_to == date.max:
        raise HTTPException(
            422,
            detail={
                "code": "invalid_dates",
                "message": "La fecha final está fuera del intervalo admitido.",
            },
        )
    branches = [branch_id] if branch_id else list(context.branch_ids)
    query, columns, total_fields, description = report_query(
        report, context, branches, date_from, date_to
    )
    if export:
        result = db.execute(query.execution_options(stream_results=True)).mappings()

        def csv_rows() -> Iterator[str]:
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            yield "\ufeff"
            writer.writerow([column["label"] for column in columns])
            yield buffer.getvalue()
            try:
                for row in result:
                    buffer.seek(0)
                    buffer.truncate(0)
                    cells = []
                    for column in columns:
                        item = row[column["key"]]
                        cell = (
                            "Desconocido"
                            if item is None and column["type"] in {"money", "decimal"}
                            else ""
                            if item is None
                            else str(item)
                        )
                        if item is not None and column["type"] == "money":
                            cell = str(Decimal(item).quantize(Decimal("0.01")))
                        if isinstance(item, str) and cell.lstrip().startswith(("=", "+", "-", "@")):
                            cell = "'" + cell
                        cells.append(cell)
                    writer.writerow(cells)
                    yield buffer.getvalue()
            finally:
                result.close()

        return StreamingResponse(
            csv_rows(),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="traceflow-{report}.csv"'},
        )
    all_rows = query.order_by(None).subquery()
    count = db.scalar(select(func.count()).select_from(all_rows)) or 0
    totals: dict[str, str | None] = {}
    for key in total_fields:
        field = all_rows.c[key]
        amount, missing = db.execute(
            select(func.coalesce(func.sum(field), 0), func.count() - func.count(field)).select_from(
                all_rows
            )
        ).one()
        totals[key] = (
            None
            if missing
            else str(
                Decimal(amount).quantize(
                    Decimal("1") if key == "unknown_cost_lines" else Decimal("0.01")
                )
            )
        )
    rows = db.execute(query.offset((page - 1) * 50).limit(50)).mappings().all()
    types = {col["key"]: col["type"] for col in columns}

    def value(key: str, item: Any) -> Any:
        if item is None:
            return None
        if types.get(key) == "money":
            return str(Decimal(item).quantize(Decimal("0.01")))
        if isinstance(item, Decimal):
            return format(item, "f")
        if isinstance(item, UUID):
            return str(item)
        return item

    branch_rows = db.execute(
        select(Branch.id, Branch.name)
        .where(Branch.company_id == context.company_id, Branch.id.in_(context.branch_ids))
        .order_by(Branch.name, Branch.id)
    ).all()
    return {
        "report": report,
        "description": description,
        "columns": columns,
        "items": [{key: value(key, item) for key, item in row.items()} for row in rows],
        "total": count,
        "page": page,
        "page_size": 50,
        "totals": totals,
        "branches": [{"id": str(branch.id), "name": branch.name} for branch in branch_rows],
    }
