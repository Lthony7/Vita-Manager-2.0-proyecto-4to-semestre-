from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    Branch,
    CashMovement,
    CashSession,
    Client,
    Expense,
    InventoryMovement,
    Product,
    Purchase,
    PurchaseLine,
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
from app.modules.transactions.schemas import (
    CashMovementCreate,
    CashMovementRead,
    CashSessionClose,
    CashSessionOpen,
    CashSessionRead,
    ExpenseCreate,
    ExpenseRead,
    PurchaseCreate,
    PurchaseListItem,
    PurchaseRead,
    SaleCreate,
    SaleListItem,
    SalePaymentCreate,
    SalePaymentRead,
    SaleRead,
)

sales_router = APIRouter(prefix="/sales", tags=["Ventas y facturas"])
cash_router = APIRouter(prefix="/cash-sessions", tags=["Caja"])
purchases_router = APIRouter(prefix="/purchases", tags=["Compras y cuentas por pagar"])
expenses_router = APIRouter(prefix="/expenses", tags=["Gastos"])


@expenses_router.get("", response_model=list[ExpenseRead])
def list_expenses(
    branch_id: UUID | None = Query(default=None),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[Expense]:
    require_permission("expenses:manage")(context)
    branches = [ensure_branch(db, context, branch_id).id] if branch_id else list(context.branch_ids)
    return list(
        db.scalars(
            select(Expense)
            .where(Expense.company_id == context.company_id, Expense.branch_id.in_(branches))
            .order_by(Expense.created_at.desc())
            .limit(200)
        ).all()
    )


@expenses_router.post("", response_model=ExpenseRead, status_code=201)
def create_expense(
    payload: ExpenseCreate,
    idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> Expense:
    require_permission("expenses:manage")(context)
    existing = db.scalar(
        select(Expense).where(
            Expense.company_id == context.company_id,
            Expense.idempotency_key == idempotency_key,
        )
    )
    if existing:
        return existing
    branch = ensure_branch(db, context, payload.branch_id)
    session = db.scalar(
        select(CashSession)
        .where(
            CashSession.company_id == context.company_id,
            CashSession.branch_id == branch.id,
            CashSession.status == "open",
        )
        .with_for_update()
    )
    if session is None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "cash_session_required",
                "message": "Abre la caja de esta sucursal antes de registrar gastos.",
            },
        )
    expense_id, movement_id = uuid4(), uuid4()
    expense = Expense(
        id=expense_id,
        company_id=context.company_id,
        branch_id=branch.id,
        session_id=session.id,
        user_id=context.user_id,
        cash_movement_id=movement_id,
        category=payload.category,
        description=payload.description,
        amount=payload.amount,
        payment_method=payload.payment_method,
        receipt_reference=payload.receipt_reference,
        idempotency_key=idempotency_key,
    )
    movement = CashMovement(
        id=movement_id,
        company_id=context.company_id,
        session_id=session.id,
        branch_id=branch.id,
        user_id=context.user_id,
        movement_type="expense",
        amount=payload.amount,
        method=payload.payment_method,
        affects_cash=payload.payment_method == "cash",
        description=f"{payload.category}: {payload.description}",
        source_type="expense",
        source_id=expense_id,
    )
    db.add_all([expense, movement])
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing = db.scalar(
            select(Expense).where(
                Expense.company_id == context.company_id,
                Expense.idempotency_key == idempotency_key,
            )
        )
        if existing:
            return existing
        raise HTTPException(
            status_code=409,
            detail={"code": "expense_conflict", "message": "No se pudo registrar el gasto."},
        ) from exc
    db.refresh(expense)
    return expense


def ensure_branch(db: Session, context: TenantContext, branch_id: UUID) -> Branch:
    if branch_id not in context.branch_ids:
        raise HTTPException(
            status_code=403,
            detail={"code": "branch_access_denied", "message": "No tienes acceso a esa sucursal."},
        )
    branch = db.scalar(
        select(Branch).where(
            Branch.id == branch_id,
            Branch.company_id == context.company_id,
            Branch.status == "active",
        )
    )
    if branch is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "branch_not_found", "message": "No se encontró la sucursal."},
        )
    return branch


def invoice_or_404(db: Session, context: TenantContext, invoice_id: UUID) -> SaleInvoice:
    invoice = db.scalar(
        select(SaleInvoice).where(
            SaleInvoice.id == invoice_id,
            SaleInvoice.company_id == context.company_id,
            SaleInvoice.branch_id.in_(context.branch_ids),
        )
    )
    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "sale_not_found", "message": "No se encontró la venta."},
        )
    return invoice


def invoice_response(
    db: Session, context: TenantContext, invoice: SaleInvoice
) -> dict[str, object]:
    client = db.scalar(
        select(Client).where(
            Client.id == invoice.client_id,
            Client.company_id == context.company_id,
        )
    )
    lines = db.scalars(
        select(SaleLine)
        .where(SaleLine.invoice_id == invoice.id, SaleLine.company_id == context.company_id)
        .order_by(SaleLine.id)
    ).all()
    paid = db.scalar(
        select(func.coalesce(func.sum(SalePayment.amount), 0)).where(
            SalePayment.invoice_id == invoice.id,
            SalePayment.company_id == context.company_id,
        )
    ) or Decimal("0")
    return {
        "id": invoice.id,
        "code": invoice.code,
        "branch_id": invoice.branch_id,
        "client_id": invoice.client_id,
        "client_name": client.full_name if client else "Cliente",
        "user_id": invoice.user_id,
        "subtotal": invoice.subtotal,
        "tax_total": invoice.tax_total,
        "total": invoice.total,
        "amount_paid": paid,
        "balance_due": max(invoice.total - paid, Decimal("0")),
        "status": invoice.status,
        "notes": invoice.notes,
        "created_at": invoice.created_at,
        "lines": [
            {
                "id": line.id,
                "product_id": line.product_id,
                "product_name": line.product_name,
                "quantity": line.quantity,
                "unit_price": line.unit_price,
                "line_total": line.line_total,
            }
            for line in lines
        ],
    }


def payment_response(payment: SalePayment) -> dict[str, object]:
    return {
        "id": payment.id,
        "invoice_id": payment.invoice_id,
        "amount": payment.amount,
        "method": payment.method,
        "created_at": payment.created_at,
    }


def cash_session_response(db: Session, session: CashSession) -> dict[str, object]:
    cash_delta = db.scalar(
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
        ).where(
            CashMovement.session_id == session.id,
            CashMovement.company_id == session.company_id,
            CashMovement.affects_cash.is_(True),
        )
    ) or Decimal("0")
    expected = session.expected_cash
    if session.status == "open":
        expected = session.opening_cash + cash_delta
    difference = (
        session.counted_cash - expected
        if session.counted_cash is not None and expected is not None
        else None
    )
    return {
        "id": session.id,
        "branch_id": session.branch_id,
        "opening_cash": session.opening_cash,
        "expected_cash": expected,
        "counted_cash": session.counted_cash,
        "difference": difference,
        "status": session.status,
        "opened_at": session.opened_at,
        "closed_at": session.closed_at,
    }


def purchase_response(db: Session, context: TenantContext, purchase: Purchase) -> dict[str, object]:
    supplier = db.scalar(
        select(Supplier).where(
            Supplier.id == purchase.supplier_id,
            Supplier.company_id == context.company_id,
        )
    )
    lines = db.scalars(
        select(PurchaseLine)
        .where(
            PurchaseLine.purchase_id == purchase.id, PurchaseLine.company_id == context.company_id
        )
        .order_by(PurchaseLine.id)
    ).all()
    paid = db.scalar(
        select(func.coalesce(func.sum(PurchasePayment.amount), 0)).where(
            PurchasePayment.purchase_id == purchase.id,
            PurchasePayment.company_id == context.company_id,
        )
    ) or Decimal("0")
    return {
        "id": purchase.id,
        "code": purchase.code,
        "branch_id": purchase.branch_id,
        "supplier_id": purchase.supplier_id,
        "supplier_name": supplier.name if supplier else "Proveedor",
        "user_id": purchase.user_id,
        "subtotal": purchase.subtotal,
        "total": purchase.total,
        "amount_paid": paid,
        "balance_due": max(purchase.total - paid, Decimal("0")),
        "status": purchase.status,
        "notes": purchase.notes,
        "created_at": purchase.created_at,
        "lines": [
            {
                "id": line.id,
                "product_id": line.product_id,
                "product_name": line.product_name,
                "quantity": line.quantity,
                "unit_cost": line.unit_cost,
                "line_total": line.line_total,
            }
            for line in lines
        ],
    }


def purchase_or_404(db: Session, context: TenantContext, purchase_id: UUID) -> Purchase:
    purchase = db.scalar(
        select(Purchase).where(
            Purchase.id == purchase_id,
            Purchase.company_id == context.company_id,
            Purchase.branch_id.in_(context.branch_ids),
        )
    )
    if purchase is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "purchase_not_found", "message": "No se encontró la compra."},
        )
    return purchase


@sales_router.get("", response_model=list[SaleListItem])
def list_sales(
    branch_id: UUID | None = Query(default=None),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    require_permission("sales:manage")(context)
    if branch_id is not None:
        ensure_branch(db, context, branch_id)
        branches = [branch_id]
    else:
        branches = list(context.branch_ids)
    invoices = db.scalars(
        select(SaleInvoice)
        .where(
            SaleInvoice.company_id == context.company_id,
            SaleInvoice.branch_id.in_(branches),
        )
        .order_by(SaleInvoice.created_at.desc())
        .limit(100)
    ).all()
    result: list[dict[str, object]] = []
    for invoice in invoices:
        detail = invoice_response(db, context, invoice)
        result.append(
            {
                key: detail[key]
                for key in (
                    "id",
                    "code",
                    "client_id",
                    "client_name",
                    "total",
                    "amount_paid",
                    "balance_due",
                    "status",
                    "created_at",
                )
            }
        )
    return result


@sales_router.post("", response_model=SaleRead, status_code=201)
def create_sale(
    payload: SaleCreate,
    idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("sales:manage")(context)
    existing = db.scalar(
        select(SaleInvoice).where(
            SaleInvoice.company_id == context.company_id,
            SaleInvoice.idempotency_key == idempotency_key,
        )
    )
    if existing:
        return invoice_response(db, context, existing)
    branch = ensure_branch(db, context, payload.branch_id)
    client = db.scalar(
        select(Client).where(
            Client.id == payload.client_id,
            Client.company_id == context.company_id,
            Client.is_active.is_(True),
        )
    )
    if client is None:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_client",
                "message": "Selecciona un cliente activo del comercio.",
            },
        )

    quantities: dict[UUID, int] = {}
    for line in payload.lines:
        quantities[line.product_id] = quantities.get(line.product_id, 0) + line.quantity
    products = db.scalars(
        select(Product)
        .where(
            Product.id.in_(sorted(quantities, key=str)),
            Product.company_id == context.company_id,
            Product.is_active.is_(True),
        )
        .order_by(Product.id)
        .with_for_update()
    ).all()
    by_id = {product.id: product for product in products}
    if len(by_id) != len(quantities):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_product",
                "message": "Un producto no pertenece al comercio o está inactivo.",
            },
        )

    subtotal = Decimal("0.00")
    prepared: list[tuple[Product, int, Decimal, Decimal]] = []
    for product_id, quantity in quantities.items():
        product = by_id[product_id]
        current_stock = (
            db.scalar(
                select(func.coalesce(func.sum(InventoryMovement.quantity_delta), 0)).where(
                    InventoryMovement.company_id == context.company_id,
                    InventoryMovement.product_id == product_id,
                    InventoryMovement.branch_id == branch.id,
                )
            )
            or 0
        )
        if current_stock < quantity:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "insufficient_stock",
                    "message": f"Existencias insuficientes para {product.name} en esta sucursal.",
                },
            )
        line_total = (product.sale_price * quantity).quantize(Decimal("0.01"))
        subtotal += line_total
        prepared.append((product, quantity, product.sale_price, line_total))

    invoice = SaleInvoice(
        company_id=context.company_id,
        branch_id=branch.id,
        client_id=client.id,
        user_id=context.user_id,
        code=f"VTA-{datetime.now(UTC):%Y%m%d}-{uuid4().hex[:8].upper()}",
        idempotency_key=idempotency_key,
        subtotal=subtotal,
        tax_total=Decimal("0.00"),
        total=subtotal,
        notes=payload.notes,
    )
    db.add(invoice)
    db.flush()
    for product, quantity, unit_price, line_total in prepared:
        db.add(
            SaleLine(
                company_id=context.company_id,
                invoice_id=invoice.id,
                product_id=product.id,
                product_name=product.name,
                quantity=quantity,
                unit_price=unit_price,
                line_total=line_total,
            )
        )
        db.add(
            InventoryMovement(
                company_id=context.company_id,
                branch_id=branch.id,
                product_id=product.id,
                user_id=context.user_id,
                movement_type="exit",
                quantity_delta=-quantity,
                reason=f"Venta {invoice.code}",
                source_type="sale",
                source_id=invoice.id,
            )
        )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing = db.scalar(
            select(SaleInvoice).where(
                SaleInvoice.company_id == context.company_id,
                SaleInvoice.idempotency_key == idempotency_key,
            )
        )
        if existing:
            return invoice_response(db, context, existing)
        raise HTTPException(
            status_code=409,
            detail={
                "code": "sale_conflict",
                "message": "La venta no pudo guardarse por un conflicto de datos.",
            },
        ) from exc
    db.refresh(invoice)
    return invoice_response(db, context, invoice)


@sales_router.get("/{invoice_id}", response_model=SaleRead)
def get_sale(
    invoice_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("sales:manage")(context)
    return invoice_response(db, context, invoice_or_404(db, context, invoice_id))


@sales_router.get("/{invoice_id}/payments", response_model=list[SalePaymentRead])
def list_sale_payments(
    invoice_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[SalePayment]:
    require_permission("sales:manage")(context)
    invoice_or_404(db, context, invoice_id)
    return list(
        db.scalars(
            select(SalePayment)
            .where(
                SalePayment.invoice_id == invoice_id, SalePayment.company_id == context.company_id
            )
            .order_by(SalePayment.created_at, SalePayment.id)
        ).all()
    )


@sales_router.post("/{invoice_id}/payments", response_model=SalePaymentRead, status_code=201)
def create_sale_payment(
    invoice_id: UUID,
    payload: SalePaymentCreate,
    idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("sales:manage")(context)
    existing_payment = db.scalar(
        select(SalePayment).where(
            SalePayment.company_id == context.company_id,
            SalePayment.idempotency_key == idempotency_key,
        )
    )
    if existing_payment:
        if existing_payment.invoice_id != invoice_id:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "idempotency_key_reused",
                    "message": "Esta clave ya se usó en otro pago.",
                },
            )
        return payment_response(existing_payment)
    invoice = db.scalar(
        select(SaleInvoice)
        .where(
            SaleInvoice.id == invoice_id,
            SaleInvoice.company_id == context.company_id,
            SaleInvoice.branch_id.in_(context.branch_ids),
        )
        .with_for_update()
    )
    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "sale_not_found", "message": "No se encontró la venta."},
        )
    if invoice.status != "pending":
        raise HTTPException(
            status_code=409,
            detail={"code": "sale_not_payable", "message": "La factura no tiene saldo pendiente."},
        )
    paid = db.scalar(
        select(func.coalesce(func.sum(SalePayment.amount), 0)).where(
            SalePayment.invoice_id == invoice.id,
            SalePayment.company_id == context.company_id,
        )
    ) or Decimal("0.00")
    balance = invoice.total - paid
    if payload.amount > balance:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "payment_exceeds_balance",
                "message": "El pago supera el saldo pendiente.",
            },
        )
    cash_session = db.scalar(
        select(CashSession)
        .where(
            CashSession.company_id == context.company_id,
            CashSession.branch_id == invoice.branch_id,
            CashSession.status == "open",
        )
        .with_for_update()
    )
    if cash_session is None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "cash_session_required",
                "message": "Abre la caja de esta sucursal antes de registrar pagos.",
            },
        )
    payment_id = uuid4()
    movement_id = uuid4()
    payment = SalePayment(
        id=payment_id,
        company_id=context.company_id,
        invoice_id=invoice.id,
        branch_id=invoice.branch_id,
        user_id=context.user_id,
        cash_movement_id=movement_id,
        amount=payload.amount,
        method=payload.method,
        idempotency_key=idempotency_key,
    )
    movement = CashMovement(
        id=movement_id,
        company_id=context.company_id,
        session_id=cash_session.id,
        branch_id=invoice.branch_id,
        user_id=context.user_id,
        movement_type="income",
        amount=payload.amount,
        method=payload.method,
        affects_cash=payload.method == "cash",
        description=f"Pago de factura {invoice.code}",
        source_type="sale_payment",
        source_id=payment_id,
    )
    db.add_all([payment, movement])
    if paid + payload.amount == invoice.total:
        invoice.status = "paid"
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing_payment = db.scalar(
            select(SalePayment).where(
                SalePayment.company_id == context.company_id,
                SalePayment.idempotency_key == idempotency_key,
            )
        )
        if existing_payment and existing_payment.invoice_id == invoice_id:
            return payment_response(existing_payment)
        raise HTTPException(
            status_code=409,
            detail={
                "code": "payment_conflict",
                "message": "El pago no pudo guardarse por un conflicto de datos.",
            },
        ) from exc
    db.refresh(payment)
    return payment_response(payment)


@purchases_router.get("", response_model=list[PurchaseListItem])
def list_purchases(
    branch_id: UUID | None = Query(default=None),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    require_permission("purchases:manage")(context)
    branches = [ensure_branch(db, context, branch_id).id] if branch_id else list(context.branch_ids)
    purchases = db.scalars(
        select(Purchase)
        .where(Purchase.company_id == context.company_id, Purchase.branch_id.in_(branches))
        .order_by(Purchase.created_at.desc())
        .limit(100)
    ).all()
    results = []
    for purchase in purchases:
        detail = purchase_response(db, context, purchase)
        results.append(
            {
                key: detail[key]
                for key in (
                    "id",
                    "code",
                    "supplier_id",
                    "supplier_name",
                    "total",
                    "amount_paid",
                    "balance_due",
                    "status",
                    "created_at",
                )
            }
        )
    return results


@purchases_router.post("", response_model=PurchaseRead, status_code=201)
def create_purchase(
    payload: PurchaseCreate,
    idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("purchases:manage")(context)
    existing = db.scalar(
        select(Purchase).where(
            Purchase.company_id == context.company_id,
            Purchase.idempotency_key == idempotency_key,
        )
    )
    if existing:
        return purchase_response(db, context, existing)
    branch = ensure_branch(db, context, payload.branch_id)
    supplier = db.scalar(
        select(Supplier).where(
            Supplier.id == payload.supplier_id,
            Supplier.company_id == context.company_id,
            Supplier.is_active.is_(True),
        )
    )
    if supplier is None:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_supplier",
                "message": "Selecciona un proveedor activo del comercio.",
            },
        )
    if len({line.product_id for line in payload.lines}) != len(payload.lines):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "duplicate_purchase_product",
                "message": "Combina las cantidades de cada producto en una sola línea.",
            },
        )
    product_ids = sorted({line.product_id for line in payload.lines}, key=str)
    products = db.scalars(
        select(Product)
        .where(
            Product.id.in_(product_ids),
            Product.company_id == context.company_id,
            Product.is_active.is_(True),
        )
        .order_by(Product.id)
        .with_for_update()
    ).all()
    product_by_id = {product.id: product for product in products}
    if len(product_by_id) != len(product_ids):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_product",
                "message": "Un producto no pertenece al comercio o está inactivo.",
            },
        )
    prepared: list[tuple[Product, int, Decimal, Decimal]] = []
    subtotal = Decimal("0.00")
    for line in payload.lines:
        product = product_by_id[line.product_id]
        line_total = (line.unit_cost * line.quantity).quantize(Decimal("0.01"))
        subtotal += line_total
        prepared.append((product, line.quantity, line.unit_cost, line_total))
    purchase = Purchase(
        company_id=context.company_id,
        branch_id=branch.id,
        supplier_id=supplier.id,
        user_id=context.user_id,
        code=f"COM-{datetime.now(UTC):%Y%m%d}-{uuid4().hex[:8].upper()}",
        idempotency_key=idempotency_key,
        subtotal=subtotal,
        total=subtotal,
        status="paid" if subtotal == 0 else "pending",
        notes=payload.notes,
    )
    db.add(purchase)
    db.flush()
    for product, quantity, unit_cost, line_total in prepared:
        product.cost_price = unit_cost
        db.add(
            PurchaseLine(
                company_id=context.company_id,
                purchase_id=purchase.id,
                product_id=product.id,
                product_name=product.name,
                quantity=quantity,
                unit_cost=unit_cost,
                line_total=line_total,
            )
        )
        db.add(
            InventoryMovement(
                company_id=context.company_id,
                branch_id=branch.id,
                product_id=product.id,
                user_id=context.user_id,
                movement_type="entry",
                quantity_delta=quantity,
                reason=f"Compra {purchase.code}",
                source_type="purchase",
                source_id=purchase.id,
            )
        )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing = db.scalar(
            select(Purchase).where(
                Purchase.company_id == context.company_id,
                Purchase.idempotency_key == idempotency_key,
            )
        )
        if existing:
            return purchase_response(db, context, existing)
        raise HTTPException(
            status_code=409,
            detail={
                "code": "purchase_conflict",
                "message": "La compra no pudo guardarse por un conflicto de datos.",
            },
        ) from exc
    db.refresh(purchase)
    return purchase_response(db, context, purchase)


@purchases_router.get("/{purchase_id}", response_model=PurchaseRead)
def get_purchase(
    purchase_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("purchases:manage")(context)
    return purchase_response(db, context, purchase_or_404(db, context, purchase_id))


@purchases_router.post("/{purchase_id}/payments", response_model=SalePaymentRead, status_code=201)
def create_purchase_payment(
    purchase_id: UUID,
    payload: SalePaymentCreate,
    idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("purchases:manage")(context)
    existing_payment = db.scalar(
        select(PurchasePayment).where(
            PurchasePayment.company_id == context.company_id,
            PurchasePayment.idempotency_key == idempotency_key,
        )
    )
    if existing_payment:
        if existing_payment.purchase_id != purchase_id:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "idempotency_key_reused",
                    "message": "Esta clave ya se usó en otra operación.",
                },
            )
        return {
            "id": existing_payment.id,
            "invoice_id": existing_payment.purchase_id,
            "amount": existing_payment.amount,
            "method": existing_payment.method,
            "created_at": existing_payment.created_at,
        }
    purchase = db.scalar(
        select(Purchase)
        .where(
            Purchase.id == purchase_id,
            Purchase.company_id == context.company_id,
            Purchase.branch_id.in_(context.branch_ids),
        )
        .with_for_update()
    )
    if purchase is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "purchase_not_found", "message": "No se encontró la compra."},
        )
    if purchase.status != "pending":
        raise HTTPException(
            status_code=409,
            detail={
                "code": "purchase_not_payable",
                "message": "La compra no tiene saldo pendiente.",
            },
        )
    paid = db.scalar(
        select(func.coalesce(func.sum(PurchasePayment.amount), 0)).where(
            PurchasePayment.purchase_id == purchase.id,
            PurchasePayment.company_id == context.company_id,
        )
    ) or Decimal("0.00")
    if payload.amount > purchase.total - paid:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "payment_exceeds_balance",
                "message": "El pago supera el saldo pendiente.",
            },
        )
    cash_session = db.scalar(
        select(CashSession)
        .where(
            CashSession.company_id == context.company_id,
            CashSession.branch_id == purchase.branch_id,
            CashSession.status == "open",
        )
        .with_for_update()
    )
    if cash_session is None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "cash_session_required",
                "message": "Abre la caja de esta sucursal antes de registrar pagos.",
            },
        )
    payment_id = uuid4()
    movement_id = uuid4()
    payment = PurchasePayment(
        id=payment_id,
        company_id=context.company_id,
        purchase_id=purchase.id,
        branch_id=purchase.branch_id,
        user_id=context.user_id,
        cash_movement_id=movement_id,
        amount=payload.amount,
        method=payload.method,
        idempotency_key=idempotency_key,
    )
    movement = CashMovement(
        id=movement_id,
        company_id=context.company_id,
        session_id=cash_session.id,
        branch_id=purchase.branch_id,
        user_id=context.user_id,
        movement_type="expense",
        amount=payload.amount,
        method=payload.method,
        affects_cash=payload.method == "cash",
        description=f"Pago de compra {purchase.code}",
        source_type="purchase_payment",
        source_id=payment_id,
    )
    db.add_all([payment, movement])
    if paid + payload.amount == purchase.total:
        purchase.status = "paid"
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing_payment = db.scalar(
            select(PurchasePayment).where(
                PurchasePayment.company_id == context.company_id,
                PurchasePayment.idempotency_key == idempotency_key,
            )
        )
        if existing_payment and existing_payment.purchase_id == purchase_id:
            return {
                "id": existing_payment.id,
                "invoice_id": existing_payment.purchase_id,
                "amount": existing_payment.amount,
                "method": existing_payment.method,
                "created_at": existing_payment.created_at,
            }
        raise HTTPException(
            status_code=409,
            detail={"code": "payment_conflict", "message": "No se pudo registrar el pago."},
        ) from exc
    db.refresh(payment)
    return {
        "id": payment.id,
        "invoice_id": payment.purchase_id,
        "amount": payment.amount,
        "method": payment.method,
        "created_at": payment.created_at,
    }


@cash_router.post("", response_model=CashSessionRead, status_code=201)
def open_cash_session(
    payload: CashSessionOpen,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("cash:manage")(context)
    branch = ensure_branch(db, context, payload.branch_id)
    active = db.scalar(
        select(CashSession).where(
            CashSession.company_id == context.company_id,
            CashSession.branch_id == branch.id,
            CashSession.status == "open",
        )
    )
    if active:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "cash_already_open",
                "message": "Ya existe una caja abierta para esta sucursal.",
            },
        )
    session = CashSession(
        company_id=context.company_id,
        branch_id=branch.id,
        opened_by=context.user_id,
        opening_cash=payload.opening_cash,
    )
    db.add(session)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail={
                "code": "cash_already_open",
                "message": "Ya existe una caja abierta para esta sucursal.",
            },
        ) from exc
    db.refresh(session)
    return cash_session_response(db, session)


@cash_router.get("/current", response_model=CashSessionRead | None)
def current_cash_session(
    branch_id: UUID = Query(),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object] | None:
    require_permission("cash:manage")(context)
    branch = ensure_branch(db, context, branch_id)
    session = db.scalar(
        select(CashSession).where(
            CashSession.company_id == context.company_id,
            CashSession.branch_id == branch.id,
            CashSession.status == "open",
        )
    )
    return cash_session_response(db, session) if session else None


@cash_router.get("/{session_id}/movements", response_model=list[CashMovementRead])
def list_cash_movements(
    session_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[CashMovement]:
    require_permission("cash:manage")(context)
    session = db.scalar(
        select(CashSession).where(
            CashSession.id == session_id,
            CashSession.company_id == context.company_id,
            CashSession.branch_id.in_(context.branch_ids),
        )
    )
    if session is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "cash_session_not_found", "message": "No se encontró la caja."},
        )
    return list(
        db.scalars(
            select(CashMovement)
            .where(
                CashMovement.session_id == session.id, CashMovement.company_id == context.company_id
            )
            .order_by(CashMovement.created_at, CashMovement.id)
        ).all()
    )


@cash_router.post("/{session_id}/movements", response_model=CashMovementRead, status_code=201)
def create_cash_movement(
    session_id: UUID,
    payload: CashMovementCreate,
    idempotency_key: str = Header(min_length=8, max_length=100, alias="Idempotency-Key"),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> CashMovement:
    require_permission("cash:manage")(context)
    existing = db.scalar(
        select(CashMovement).where(
            CashMovement.company_id == context.company_id,
            CashMovement.idempotency_key == idempotency_key,
        )
    )
    if existing:
        if existing.session_id != session_id:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "idempotency_key_reused",
                    "message": "Esta clave ya se usó en otro movimiento.",
                },
            )
        return existing
    session = db.scalar(
        select(CashSession)
        .where(
            CashSession.id == session_id,
            CashSession.company_id == context.company_id,
            CashSession.branch_id.in_(context.branch_ids),
        )
        .with_for_update()
    )
    if session is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "cash_session_not_found", "message": "No se encontró la caja."},
        )
    if session.status != "open":
        raise HTTPException(
            status_code=409,
            detail={"code": "cash_session_closed", "message": "La caja está cerrada."},
        )
    movement = CashMovement(
        company_id=context.company_id,
        session_id=session.id,
        branch_id=session.branch_id,
        user_id=context.user_id,
        movement_type=payload.movement_type,
        amount=payload.amount,
        method="cash",
        affects_cash=True,
        description=payload.description,
        idempotency_key=idempotency_key,
    )
    db.add(movement)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing = db.scalar(
            select(CashMovement).where(
                CashMovement.company_id == context.company_id,
                CashMovement.idempotency_key == idempotency_key,
            )
        )
        if existing and existing.session_id == session_id:
            return existing
        raise HTTPException(
            status_code=409,
            detail={
                "code": "cash_movement_conflict",
                "message": "No se pudo registrar el movimiento.",
            },
        ) from exc
    db.refresh(movement)
    return movement


@cash_router.post("/{session_id}/close", response_model=CashSessionRead)
def close_cash_session(
    session_id: UUID,
    payload: CashSessionClose,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("cash:manage")(context)
    session = db.scalar(
        select(CashSession)
        .where(
            CashSession.id == session_id,
            CashSession.company_id == context.company_id,
            CashSession.branch_id.in_(context.branch_ids),
        )
        .with_for_update()
    )
    if session is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "cash_session_not_found", "message": "No se encontró la caja."},
        )
    if session.status != "open":
        raise HTTPException(
            status_code=409,
            detail={"code": "cash_session_closed", "message": "La caja ya está cerrada."},
        )
    cash_delta = db.scalar(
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
        ).where(
            CashMovement.session_id == session.id,
            CashMovement.company_id == context.company_id,
            CashMovement.affects_cash.is_(True),
        )
    ) or Decimal("0")
    session.expected_cash = session.opening_cash + cash_delta
    session.counted_cash = payload.counted_cash
    session.status = "closed"
    session.closed_by = context.user_id
    session.closed_at = datetime.now(UTC)
    db.commit()
    db.refresh(session)
    return cash_session_response(db, session)
