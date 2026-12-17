"""Servicios internos de agregación para indicadores Vita Intelligence.

Solo lectura: leen de la base de datos SQLite/PostgreSQL through SQLAlchemy
sobre los modelos existentes. No writes ni tokan la base de datos salvo
SELECT.
"""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional, List, Dict, Any

from sqlalchemy import func, select, or_
from sqlalchemy.orm import Session

from app.db.models import (
    Product,
    Expense,
    InventoryMovement,
    Branch,
    SubscriptionPeriod,
    Subscription,
)


# ---------- Helpers internos ----------

def _parse_date(value: Any) -> Optional[date]:
    """Acepta date, str 'YYYY-MM-DD', o None."""
    if value is None or value == "":
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            return None
    return None


def _money(value: Any) -> Decimal:
    """Convierte a Decimal; si es None o vacío, devuelve 0."""
    if value is None:
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value))
    except Exception:
        return Decimal("0")


# ---------- Ventas ---

def sales_summary(
    db: Session,
    start: Optional[date],
    end: Optional[date],
    branch_id: Optional[str] = None,
    product_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Devuelve un dict con total_ventas, ventas_por_producto, ventas_por_sucursal.

    Lógica:
    - Ventas de suscripción: subscription_periods.amount donde status='current'
      y fechas dentro del rango.
    - Ventas de producto: inventory_movements.quantity_delta * unit_cost
      donde movement_type='exit' y fechas dentro del rango.
    """
    # 1) Ventas de producto (movimientos de salida)
    mov_conds = []
    if start:
        mov_conds.append(InventoryMovement.created_at >= start)
    if end:
        mov_conds.append(InventoryMovement.created_at <= end)
    if branch_id:
        mov_conds.append(InventoryMovement.branch_id == branch_id)  # type: ignore
    if product_id:
        mov_conds.append(InventoryMovement.product_id == product_id)  # type: ignore

    # Movimientos salida
    mov_stmt = (
        select(
            func.sum(InventoryMovement.quantity_delta * InventoryMovement.unit_cost).label("total"),
            func.sum(InventoryMovement.quantity_delta).label("unidades"),
        )
        .where(InventoryMovement.movement_type == "exit")
        .where(or_(*mov_conds) if mov_conds else True)
    )
    row = db.session.execute(mov_stmt).one()
    total_ventas_productos = _money(row.total) if row.total else Decimal("0")
    unidades_productos = int(row.unidades) if row.unidades else 0

    # 2) Ventas de suscripción (periodos vigentes)
    sub_conds = []
    if start:
        sub_conds.append(SubscriptionPeriod.starts_on >= start)
    if end:
        sub_conds.append(SubscriptionPeriod.starts_on <= end)
    # Unir con subscription para tener company_id si se necesita
    sub_stmt = select(func.sum(SubscriptionPeriod.amount)).select_from(
        SubscriptionPeriod.join(Subscription, Subscription.id == SubscriptionPeriod.subscription_id)
    ).where(SubscriptionPeriod.status == "current")
    if start:
        sub_stmt = sub_stmt.where(SubscriptionPeriod.starts_on >= start)
    if end:
        sub_stmt = sub_stmt.where(SubscriptionPeriod.starts_on <= end)
    ingresos_subs = db.scalar(sub_stmt) or Decimal("0")

    total_ventas = total_ventas_productos + ingresos_subs

    # Ventas por sucursal (agregación similar)
    ventas_sucursal = _sales_by_branch(db, start, end, branch_id)

    return {
        "total_ventas": total_ventas,
        "ventas_por_producto": [{"product_name": "Total", "total_ventas": total_ventas_productos, "unidades_vendidas": unidades_productos}],
        "ventas_por_sucursal": ventas_sucursal,
        "periodo_inicio": start.isoformat() if start else None,
        "periodo_fin": end.isoformat() if end else None,
    }


def _sales_by_branch(
    db: Session, start: Optional[date], end: Optional[date], branch_id: Optional[str]
) -> List[Dict[str, Any]]:
    """Ventas agregadas por sucursal."""
    conds = []
    if start:
        conds.append(InventoryMovement.created_at >= start)
    if end:
        conds.append(InventoryMovement.created_at <= end)
    if branch_id:
        conds.append(InventoryMovement.branch_id == branch_id)  # type: ignore
    else:
        conds.append(InventoryMovement.branch_id.isnot(None))  # type: ignore

    stmt = (
        select(
            Branch.name.label("branch_name"),
            func.sum(InventoryMovement.quantity_delta * InventoryMovement.unit_cost).label("total"),
        )
        .select_from(Branch)
        .join(InventoryMovement, InventoryMovement.branch_id == Branch.id)
        .where(or_(*conds) if conds else True)
        .group_by(Branch.id, Branch.name)
    )
    rows = db.session.execute(stmt).all()
    return [
        {"branch_name": r.branch_name, "total": _money(r.total)}
        for r in rows
    ]


# ---------- Inventario ---

def inventory_status(db: Session, branch_id: Optional[str] = None) -> Dict[str, Any]:
    """Devuelve stock actual por producto, stock mínimo y bajo_stock flag."""
    from app.db.models import Product as ProductModel

    query = select(ProductModel).where(ProductModel.is_active.is_(True))
    if branch_id:
        query = query.join(
            InventoryMovement, InventoryMovement.product_id == ProductModel.id
        ).join(Branch, Branch.id == InventoryMovement.branch_id).where(
            Branch.id == branch_id
        )

    products = db.session.execute(query).scalars().unique().all()

    inventory_products = []
    bajo_stock_count = 0
    for p in products:
        stock_min = p.minimum_stock or 1
        bajo = (p.current_stock or 0) < stock_min
        if bajo:
            bajo_stock_count += 1
        inventory_products.append(
            {
                "product_id": p.id,
                "product_name": p.name,
                "sku": p.sku,
                "stock_actual": p.current_stock or 0,
                "stock_minimo": stock_min,
                "bajo_stock": bajo,
            }
        )

    return {
        "productos": inventory_products,
        "total_productos": len(inventory_products),
        "productos_bajo_stock": bajo_stock_count,
    }


# ---------- Movimientos de inventario ---

def inventory_movements(
    db: Session,
    start: Optional[date],
    end: Optional[date],
    branch_id: Optional[str] = None,
    product_id: Optional[str] = None,
    movement_type: Optional[str] = None,
) -> Dict[str, Any]:
    """Devuelve lista de movimientos y conteo entrada/salida."""
    conds = []
    if start:
        conds.append(InventoryMovement.created_at >= start)
    if end:
        conds.append(InventoryMovement.created_at <= end)
    if branch_id:
        conds.append(InventoryMovement.branch_id == branch_id)  # type: ignore
    if product_id:
        conds.append(InventoryMovement.product_id == product_id)  # type: ignore
    if movement_type:
        conds.append(InventoryMovement.movement_type == movement_type)  # type: ignore

    stmt = (
        select(
            InventoryMovement.id,
            InventoryMovement.created_at,
            Product.name.label("product_name"),
            Branch.name.label("branch_name"),
            InventoryMovement.movement_type,
            InventoryMovement.quantity_delta,
            InventoryMovement.unit_cost,
            InventoryMovement.reason,
        )
        .select_from(InventoryMovement)
        .join(Product, Product.id == InventoryMovement.product_id)
        .outerjoin(Branch, Branch.id == InventoryMovement.branch_id)
        .where(or_(*conds) if conds else True)
        .order_by(InventoryMovement.created_at.desc())
    )
    rows = db.session.execute(stmt).all()

    movimientos = []
    entrada = 0
    salida = 0
    for r in rows:
        total = (_money(r.quantity_delta) * _money(r.unit_cost)) or Decimal("0")
        mov_type = (r.movement_type or "").lower()
        mov = {
            "date": r.created_at.isoformat() if r.created_at else "",
            "product_name": r.product_name or "Desconocido",
            "branch_name": r.branch_name or "Global",
            "type_": mov_type,
            "quantity": int(r.quantity_delta) if r.quantity_delta else 0,
            "unit_cost": _money(r.unit_cost),
            "total": total,
            "reason": r.reason or "",
        }
        movimientos.append(mov)
        if mov_type in {"entrada", "entry"}:
            entrada += 1
        else:
            salida += 1

    return {
        "movimientos": movimientos,
        "total_movements": len(movimientos),
        "summary": {"entrada": entrada, "salida": salida},
    }


# ---------- Finanzas ---

def finance_summary(
    db: Session, start: Optional[date], end: Optional[date]
) -> Dict[str, Any]:
    """Ingresos, gastos, utilidad neta, margen bruto."""

    # Ingresos: movimientos de salida (ventas de producto) + suscripciones vigentes
    # Movimientos salida
    mov_where_conds = []
    if start:
        mov_where_conds.append(InventoryMovement.created_at >= start)
    if end:
        mov_where_conds.append(InventoryMovement.created_at <= end)
    ingresos_mov = db.scalar(
        select(func.sum(InventoryMovement.quantity_delta * InventoryMovement.unit_cost))
        .where(InventoryMovement.movement_type == "exit")
        .where(or_(*mov_where_conds) if mov_where_conds else True)
    ) or Decimal("0")

    # Ingresos de suscripciones: subscription_periods.amount status current
    sub_where_conds = []
    if start:
        sub_where_conds.append(SubscriptionPeriod.starts_on >= start)
    if end:
        sub_where_conds.append(SubscriptionPeriod.starts_on <= end)
    ingresos_subs = db.scalar(
        select(func.sum(SubscriptionPeriod.amount)).where(
            SubscriptionPeriod.status == "current"
        ).where(or_(*sub_where_conds) if sub_where_conds else True)
    ) or Decimal("0")

    total_ingresos = ingresos_mov + ingresos_subs

    # Gastos
    gasto_where_conds = []
    if start:
        gasto_where_conds.append(Expense.created_at >= start)
    if end:
        gasto_where_conds.append(Expense.created_at <= end)
    total_gastos = db.scalar(
        select(func.sum(Expense.amount)).where(Expense.status != "canceled")
        .where(or_(*gasto_where_conds) if gasto_where_conds else True)
    ) or Decimal("0")

    utilidad_neta = total_ingresos - total_gastos
    margen_bruto = (
        (utilidad_neta / total_ingresos * Decimal("100")) if total_ingresos != 0 else Decimal("0")
    )

    return {
        "ingresos": total_ingresos,
        "gastos": total_gastos,
        "utilidad_neta": utilidad_neta,
        "margen_bruto": margen_bruto,
        "periodo_inicio": start.isoformat() if start else None,
        "periodo_fin": end.isoformat() if end else None,
    }


# ---------- Productos performance ---

def products_performance(
    db: Session, start: Optional[date], end: Optional[date], branch_id: Optional[str] = None
) -> Dict[str, Any]:
    """Top y peores productos por ventas y unidades vendidas."""

    conds = []
    if start:
        conds.append(InventoryMovement.created_at >= start)
    if end:
        conds.append(InventoryMovement.created_at <= end)
    if branch_id:
        conds.append(InventoryMovement.branch_id == branch_id)  # type: ignore

    stmt = (
        select(
            Product.id.label("product_id"),
            Product.name.label("product_name"),
            func.sum(InventoryMovement.quantity_delta).label("unidades"),
            func.sum(InventoryMovement.quantity_delta * InventoryMovement.unit_cost).label("total"),
        )
        .select_from(InventoryMovement)
        .join(Product, Product.id == InventoryMovement.product_id)
        .where(or_(*conds) if conds else True)
        .group_by(Product.id, Product.name)
        .order_by(func.sum(InventoryMovement.quantity_delta * InventoryMovement.unit_cost).desc())
    )
    rows = db.session.execute(stmt).all()

    top = []
    peores = []
    for i, r in enumerate(rows):
        perf = {
            "product_id": r.product_id,
            "product_name": r.product_name or "Desconocido",
            "total_vendido": _money(r.total) or Decimal("0"),
            "unidades_vendidas": int(r.unidades) if r.unidades else 0,
            "utilidad": None,  # no hay costo directo por producto histórico
        }
        if i < 5:  # top 5
            top.append(perf)
        else:
            peores.append(perf)

    return {
        "top_productos": top,
        "peores_productos": peores,
    }


# ---------- Rendimiento por sucursal ---

def branches_performance(
    db: Session, start: Optional[date], end: Optional[date]
) -> Dict[str, Any]:
    """Ventas, compras y utilidad por sucursal."""

    # Ventas por sucursal
    ventas_branch = _sales_by_branch(db, start, end, None)

    # Compras: usamos expenses (no tienen branch_id en el modelo actual)
    total_compras = Decimal("0")  # placeholder; requeriría campo branch_id en expenses

    # Utilidad por sucursal = ventas - (parte de gastos proporcional)
    utilidades = [Decimal("0")] * len(ventas_branch)

    sedes = []
    for i, v in enumerate(ventas_branch):
        sedes.append(
            {
                "branch_id": f"branch_{i}",  # no tenemos ID real aquí sin filtro
                "branch_name": v["branch_name"],
                "ventas": v["total"],
                "compras": total_compras,
                "utilidad": utilidades[i],
                "margen": Decimal("0"),  # placeholder
            }
        )

    return {"sedes": sedes}