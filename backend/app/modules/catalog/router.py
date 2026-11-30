from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import (
    Branch,
    InventoryMovement,
    Product,
    ProductCategory,
    Supplier,
)
from app.db.session import get_db
from app.modules.catalog.schemas import (
    CategoryCreate,
    CategoryRead,
    InventoryMovementCreate,
    InventoryMovementRead,
    ProductRead,
    ProductWrite,
    SupplierRead,
    SupplierWrite,
)
from app.modules.identity.context import (
    TenantContext,
    get_current_tenant_context,
    require_permission,
)

router = APIRouter(tags=["Catálogo e inventario"])


def not_found(entity: str) -> HTTPException:
    return HTTPException(
        status_code=404,
        detail={"code": f"{entity}_not_found", "message": "No se encontró el registro solicitado."},
    )


def duplicate_error(field: str) -> HTTPException:
    return HTTPException(
        status_code=409,
        detail={"code": f"duplicate_{field}", "message": "Ya existe un registro con ese dato."},
    )


def ensure_related_records(db: Session, context: TenantContext, payload: ProductWrite) -> None:
    if payload.category_id is not None:
        category = db.scalar(
            select(ProductCategory).where(
                ProductCategory.id == payload.category_id,
                ProductCategory.company_id == context.company_id,
                ProductCategory.is_active.is_(True),
            )
        )
        if category is None:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "invalid_category",
                    "message": "Selecciona una categoría activa del comercio.",
                },
            )
    if payload.supplier_id is not None:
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


def product_response(db: Session, product: Product, context: TenantContext) -> dict[str, object]:
    category_name = (
        db.scalar(
            select(ProductCategory.name).where(
                ProductCategory.id == product.category_id,
                ProductCategory.company_id == context.company_id,
            )
        )
        if product.category_id
        else None
    )
    supplier_name = (
        db.scalar(
            select(Supplier.name).where(
                Supplier.id == product.supplier_id,
                Supplier.company_id == context.company_id,
            )
        )
        if product.supplier_id
        else None
    )
    stock = (
        db.scalar(
            select(func.coalesce(func.sum(InventoryMovement.quantity_delta), 0)).where(
                InventoryMovement.company_id == context.company_id,
                InventoryMovement.product_id == product.id,
                InventoryMovement.branch_id.in_(context.branch_ids),
            )
        )
        or 0
    )
    return {
        "id": product.id,
        "sku": product.sku,
        "name": product.name,
        "unit": product.unit,
        "category_id": product.category_id,
        "category_name": category_name,
        "supplier_id": product.supplier_id,
        "supplier_name": supplier_name,
        "sale_price": product.sale_price,
        "cost_price": product.cost_price,
        "minimum_stock": product.minimum_stock,
        "stock": int(stock),
        "is_active": product.is_active,
        "created_at": product.created_at,
    }


@router.get("/categories", response_model=list[CategoryRead])
def list_categories(
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[ProductCategory]:
    require_permission("catalog:manage")(context)
    return list(
        db.scalars(
            select(ProductCategory)
            .where(
                ProductCategory.company_id == context.company_id,
                ProductCategory.is_active.is_(True),
            )
            .order_by(ProductCategory.name)
        ).all()
    )


@router.post("/categories", response_model=CategoryRead, status_code=201)
def create_category(
    payload: CategoryCreate,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> ProductCategory:
    require_permission("catalog:manage")(context)
    category = ProductCategory(company_id=context.company_id, name=payload.name)
    db.add(category)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise duplicate_error("category_name") from exc
    db.refresh(category)
    return category


@router.put("/categories/{category_id}", response_model=CategoryRead)
def update_category(
    category_id: UUID,
    payload: CategoryCreate,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> ProductCategory:
    require_permission("catalog:manage")(context)
    category = db.scalar(
        select(ProductCategory).where(
            ProductCategory.id == category_id,
            ProductCategory.company_id == context.company_id,
            ProductCategory.is_active.is_(True),
        )
    )
    if category is None:
        raise not_found("category")
    category.name = payload.name
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise duplicate_error("category_name") from exc
    db.refresh(category)
    return category


@router.delete("/categories/{category_id}", status_code=204)
def deactivate_category(
    category_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> None:
    require_permission("catalog:manage")(context)
    category = db.scalar(
        select(ProductCategory).where(
            ProductCategory.id == category_id,
            ProductCategory.company_id == context.company_id,
            ProductCategory.is_active.is_(True),
        )
    )
    if category is None:
        raise not_found("category")
    category.is_active = False
    db.commit()


@router.get("/suppliers", response_model=list[SupplierRead])
def list_suppliers(
    search: str | None = Query(default=None, max_length=100),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[Supplier]:
    require_permission("catalog:manage")(context)
    query = select(Supplier).where(
        Supplier.company_id == context.company_id, Supplier.is_active.is_(True)
    )
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.where(
            or_(Supplier.name.ilike(term), Supplier.tax_id.ilike(term), Supplier.email.ilike(term))
        )
    return list(db.scalars(query.order_by(Supplier.name).limit(200)).all())


@router.post("/suppliers", response_model=SupplierRead, status_code=201)
def create_supplier(
    payload: SupplierWrite,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> Supplier:
    require_permission("catalog:manage")(context)
    supplier = Supplier(company_id=context.company_id, **payload.model_dump())
    db.add(supplier)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise duplicate_error("supplier_tax_id") from exc
    db.refresh(supplier)
    return supplier


@router.put("/suppliers/{supplier_id}", response_model=SupplierRead)
def update_supplier(
    supplier_id: UUID,
    payload: SupplierWrite,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> Supplier:
    require_permission("catalog:manage")(context)
    supplier = db.scalar(
        select(Supplier).where(
            Supplier.id == supplier_id,
            Supplier.company_id == context.company_id,
            Supplier.is_active.is_(True),
        )
    )
    if supplier is None:
        raise not_found("supplier")
    for field, value in payload.model_dump().items():
        setattr(supplier, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise duplicate_error("supplier_tax_id") from exc
    db.refresh(supplier)
    return supplier


@router.delete("/suppliers/{supplier_id}", status_code=204)
def deactivate_supplier(
    supplier_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> None:
    require_permission("catalog:manage")(context)
    supplier = db.scalar(
        select(Supplier).where(
            Supplier.id == supplier_id,
            Supplier.company_id == context.company_id,
            Supplier.is_active.is_(True),
        )
    )
    if supplier is None:
        raise not_found("supplier")
    supplier.is_active = False
    db.commit()


@router.get("/products", response_model=list[ProductRead])
def list_products(
    search: str | None = Query(default=None, max_length=100),
    branch_id: UUID | None = None,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    require_permission("catalog:manage")(context)
    if branch_id is not None and branch_id not in context.branch_ids:
        raise HTTPException(
            status_code=403,
            detail={"code": "branch_access_denied", "message": "No tienes acceso a esa sucursal."},
        )
    stock = (
        select(func.coalesce(func.sum(InventoryMovement.quantity_delta), 0))
        .where(
            InventoryMovement.company_id == Product.company_id,
            InventoryMovement.product_id == Product.id,
            (
                InventoryMovement.branch_id == branch_id
                if branch_id is not None
                else InventoryMovement.branch_id.in_(context.branch_ids)
            ),
        )
        .scalar_subquery()
    )
    query = (
        select(Product, ProductCategory.name, Supplier.name, stock)
        .outerjoin(
            ProductCategory,
            (ProductCategory.id == Product.category_id)
            & (ProductCategory.company_id == Product.company_id),
        )
        .outerjoin(
            Supplier,
            (Supplier.id == Product.supplier_id) & (Supplier.company_id == Product.company_id),
        )
        .where(Product.company_id == context.company_id, Product.is_active.is_(True))
    )
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.where(or_(Product.name.ilike(term), Product.sku.ilike(term)))
    rows = db.execute(query.order_by(Product.name).limit(300)).all()
    result: list[dict[str, object]] = []
    for product, category_name, supplier_name, current_stock in rows:
        result.append(
            {
                "id": product.id,
                "sku": product.sku,
                "name": product.name,
                "unit": product.unit,
                "category_id": product.category_id,
                "category_name": category_name,
                "supplier_id": product.supplier_id,
                "supplier_name": supplier_name,
                "sale_price": product.sale_price,
                "cost_price": product.cost_price,
                "minimum_stock": product.minimum_stock,
                "stock": int(current_stock),
                "is_active": product.is_active,
                "created_at": product.created_at,
            }
        )
    return result


@router.post("/products", response_model=ProductRead, status_code=201)
def create_product(
    payload: ProductWrite,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("catalog:manage")(context)
    ensure_related_records(db, context, payload)
    product = Product(company_id=context.company_id, **payload.model_dump())
    db.add(product)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise duplicate_error("product_sku") from exc
    db.refresh(product)
    return product_response(db, product, context)


@router.put("/products/{product_id}", response_model=ProductRead)
def update_product(
    product_id: UUID,
    payload: ProductWrite,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    require_permission("catalog:manage")(context)
    product = db.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.company_id == context.company_id,
            Product.is_active.is_(True),
        )
    )
    if product is None:
        raise not_found("product")
    ensure_related_records(db, context, payload)
    for field, value in payload.model_dump().items():
        setattr(product, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise duplicate_error("product_sku") from exc
    db.refresh(product)
    return product_response(db, product, context)


@router.delete("/products/{product_id}", status_code=204)
def deactivate_product(
    product_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> None:
    require_permission("catalog:manage")(context)
    product = db.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.company_id == context.company_id,
            Product.is_active.is_(True),
        )
    )
    if product is None:
        raise not_found("product")
    product.is_active = False
    db.commit()


@router.post(
    "/products/{product_id}/movements", response_model=InventoryMovementRead, status_code=201
)
def create_inventory_movement(
    product_id: UUID,
    payload: InventoryMovementCreate,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> InventoryMovement:
    require_permission("inventory:manage")(context)
    if payload.branch_id not in context.branch_ids:
        raise HTTPException(
            status_code=403,
            detail={"code": "branch_access_denied", "message": "No tienes acceso a esa sucursal."},
        )
    branch = db.scalar(
        select(Branch).where(
            Branch.id == payload.branch_id,
            Branch.company_id == context.company_id,
            Branch.status == "active",
        )
    )
    if branch is None:
        raise not_found("branch")
    product = db.scalar(
        select(Product)
        .where(
            Product.id == product_id,
            Product.company_id == context.company_id,
            Product.is_active.is_(True),
        )
        .with_for_update()
    )
    if product is None:
        raise not_found("product")
    current_stock = int(
        db.scalar(
            select(func.coalesce(func.sum(InventoryMovement.quantity_delta), 0)).where(
                InventoryMovement.company_id == context.company_id,
                InventoryMovement.product_id == product.id,
                InventoryMovement.branch_id == branch.id,
            )
        )
        or 0
    )
    if current_stock + payload.quantity_delta < 0:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "insufficient_stock",
                "message": "El movimiento dejaría existencias negativas.",
            },
        )
    movement = InventoryMovement(
        company_id=context.company_id,
        branch_id=branch.id,
        product_id=product.id,
        user_id=context.user_id,
        movement_type=payload.movement_type,
        quantity_delta=payload.quantity_delta,
        reason=payload.reason,
    )
    db.add(movement)
    db.commit()
    db.refresh(movement)
    return movement


@router.get("/products/{product_id}/movements", response_model=list[InventoryMovementRead])
def list_inventory_movements(
    product_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> list[InventoryMovement]:
    require_permission("inventory:manage")(context)
    if (
        db.scalar(
            select(Product.id).where(
                Product.id == product_id, Product.company_id == context.company_id
            )
        )
        is None
    ):
        raise not_found("product")
    return list(
        db.scalars(
            select(InventoryMovement)
            .where(
                InventoryMovement.product_id == product_id,
                InventoryMovement.company_id == context.company_id,
                InventoryMovement.branch_id.in_(context.branch_ids),
            )
            .order_by(InventoryMovement.created_at.desc(), InventoryMovement.id)
            .limit(200)
        ).all()
    )
