"""Router de endpoints para el módulo de Compras.

Proporciona endpoints para registrar compras, recibir mercancía,
consultar historial de adquisiciones y resumen de costos.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.purchases.schemas import (
    PurchaseCreate,
    PurchaseUpdate,
    PurchaseResponse,
    PurchaseQueryParams,
    PurchaseSummary,
    PurchaseItem,
)

from ai.tool_registry import ToolRegistry

router = APIRouter(prefix="/purchases", tags=["purchases"])


# Dependency: Validar token
def get_token_data(
    authorization: Optional[str] = None,
    db: Session = Depends(get_db),
) -> Optional[TokenData]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail={"code": "invalid_token", "message": "Token de autorización inválido."},
        )
    token = authorization[len("Bearer "):].strip()
    token_data = TraceFlowTokenValidator.decode_token(token)
    if token_data is None:
        raise HTTPException(
            status_code=401,
            detail={"code": "invalid_token", "message": "No se pudo decodificar el token."},
        )
    return token_data


# Dependency: Obtener registro de herramientas
def get_tool_registry() -> ToolRegistry:
    return ToolRegistry()


@router.post(
    "/",
    response_model=PurchaseResponse,
    summary="Registrar nueva compra",
)
async def create_purchase(
    purchase: PurchaseCreate,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> PurchaseResponse:
    """Registrar una nueva compra.

    Args:
        purchase: Datos de la compra a registrar.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Compra registrada con sus detalles y totales.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "purchases:write"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para registrar compras."},
        )

    # 2. Calcular totales
    from decimal import Decimal

    subtotal = Decimal("0")
    total_discounts = Decimal("0")

    items = []
    for item_data in purchase.items:
        unit_price = Decimal(str(item_data.get("unit_price", 0)))
        quantity = item_data.get("quantity", 1)
        discount_pct = Decimal(str(item_data.get("discount_percentage", 0)))

        item_subtotal = unit_price * quantity
        item_discount = item_subtotal * discount_pct / Decimal("100")
        item_total = item_subtotal - item_discount

        subtotal += item_subtotal
        total_discounts += item_discount

        items.append(
            PurchaseItem(
                product_id=item_data.get("product_id", ""),
                product_name=item_data.get("product_name", ""),
                quantity=quantity,
                unit_price=float(unit_price),
                discount_percentage=item_data.get("discount_percentage", 0),
                total_price=float(item_total),
            )
        )

    # Impuesto
    tax_rate = Decimal(str(purchase.tax_rate))
    tax_amount = subtotal * tax_rate / Decimal("100")
    total = subtotal - total_discounts + tax_amount

    # 3. Determinar estado inicial
    status = "pending"  # Nueva compra pendiente de recibir

    return PurchaseResponse(
        id="purchase-" + str(hash(purchase.supplier_id + str(purchase.items))),
        supplier_id=purchase.supplier_id,
        branch_id=purchase.branch_id,
        items=items,
        observations=purchase.observations,
        payment_method=purchase.payment_method,
        discount_percentage=purchase.discount_percentage,
        tax_rate=purchase.tax_rate,
        subtotal=subtotal,
        discount_amount=total_discounts,
        tax_amount=tax_amount,
        total=total,
        status=status,
        purchase_date=date.today(),
        created_at=date.today(),
    )


@router.get(
    "/",
    summary="Listar compras con filtros",
)
async def list_purchases(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    supplier_id: Optional[str] = None,
    min_total: Optional[float] = None,
    max_total: Optional[float] = None,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> dict[str, Any]:
    """Listar compras con filtros opcionales.

    Args:
        start_date: Fecha inicio de consulta.
        end_date: Fecha fin de consulta.
        supplier_id: Filtrar por proveedor.
        min_total: Monto mínimo total.
        max_total: Monto máximo total.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Lista de compras coincidentes.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "purchases:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver compras."},
        )

    # 2. En implementación real, consultar BD con filtros
    _ = start_date, end_date, supplier_id, min_total, max_total, tools

    sample_purchases = [
        {
            "id": "purchase-001",
            "supplier_id": "supplier-001",
            "branch_id": None,
            "items": [
                {
                    "product_id": "prod-001",
                    "product_name": "Detergente Líquido 1L",
                    "quantity": 10,
                    "unit_price": 1.5,
                    "discount_percentage": 0.0,
                    "total_price": 15.0,
                }
            ],
            "observations": "Compra de stock inicial",
            "payment_method": "transferencia",
            "discount_percentage": 0.0,
            "tax_rate": 0.12,
            "subtotal": Decimal("15.0"),
            "discount_amount": Decimal("0.0"),
            "tax_amount": Decimal("1.80"),
            "total": Decimal("16.80"),
            "status": "received",
            "purchase_date": "2024-01-10",
            "created_at": "2024-01-10",
        },
    ]

    return {"purchases": sample_purchases, "total": len(sample_purchases)}


@router.get(
    "/summary",
    response_model=PurchaseSummary,
    summary="Resumen de compras periodo",
)
async def purchases_summary(
    start_date: date,
    end_date: date,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> PurchaseSummary:
    """Obtener resumen de compras para un período.

    Args:
        start_date: Fecha inicio del período.
        end_date: Fecha fin del período.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Resumen estadístico de compras.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "purchases:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver resumen de compras."},
        )

    # 2. En implementación real, consultar BD y calcular sumas
    _ = start_date, end_date, tools

    # Datos simulados
    return PurchaseSummary(
        total_purchases=8,
        total_cost=Decimal("145.60"),
        total_discounts=Decimal("5.20"),
        total_tax=Decimal("15.30"),
        average_ticket=Decimal("18.20"),
    )


@router.get(
    "/{purchase_id}",
    response_model=PurchaseResponse,
    summary="Obtener compra por ID",
)
async def get_purchase(
    purchase_id: str,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> PurchaseResponse:
    """Obtener una compra por su ID.

    Args:
        purchase_id: ID de la compra.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Detalles de la compra especificada.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "purchases:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver esta compra."},
        )

    # 2. En implementación real, consultar BD por ID
    return PurchaseResponse(
        id=purchase_id,
        supplier_id="supplier-001",
        branch_id=None,
        items=[
            PurchaseItem(
                product_id="prod-001",
                product_name="Detergente Líquido 1L",
                quantity: 10,
                unit_price: 1.5,
                discount_percentage: 0.0,
                total_price: 15.0,
            )
        ],
        observations: "Compra de prueba",
        payment_method: "transferencia",
        discount_percentage: 0.0,
        tax_rate: 0.12,
        subtotal: Decimal("15.0"),
        discount_amount: Decimal("0.0"),
        tax_amount: Decimal("1.80"),
        total: Decimal("16.80"),
        status: "received",
        purchase_date: date.today(),
        created_at: date.today(),
    )