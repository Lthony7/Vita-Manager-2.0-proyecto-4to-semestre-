"""Router de endpoints para el módulo de Ventas.

Proporciona endpoints para registrar ventas, cotizaciones, facturación
y consulta de historial de transacciones de ventas.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.sales.schemas import (
    SaleCreate,
    SaleUpdate,
    SaleResponse,
    SaleQueryParams,
    SaleSummary,
    SaleItem,
)

from ai.tool_registry import ToolRegistry

router = APIRouter(prefix="/sales", tags=["sales"])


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
    response_model=SaleResponse,
    summary="Registrar nueva venta",
)
async def create_sale(
    sale: SaleCreate,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> SaleResponse:
    """Registrar una nueva venta.

    Args:
        sale: Datos de la venta a registrar.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Venta registrada con sus detalles y totales.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "sales:write"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para registrar ventas."},
        )

    # 2. Calcular totales
    from decimal import Decimal

    subtotal = Decimal("0")
    total_discounts = Decimal("0")
    total_tax = Decimal("0")

    items = []
    for item_data in sale.items:
        unit_price = Decimal(str(item_data.get("unit_price", 0)))
        quantity = item_data.get("quantity", 1)
        discount_pct = Decimal(str(item_data.get("discount_percentage", 0)))

        item_subtotal = unit_price * quantity
        item_discount = item_subtotal * discount_pct / Decimal("100")
        item_total = item_subtotal - item_discount

        subtotal += item_subtotal
        total_discounts += item_discount

        items.append(
            SaleItem(
                product_id=item_data.get("product_id", ""),
                product_name=item_data.get("product_name", ""),
                quantity=quantity,
                unit_price=float(unit_price),
                discount_percentage=item_data.get("discount_percentage", 0),
                total_price=float(item_total),
            )
        )

    # Impuesto sobre la subtotal
    tax_rate = Decimal(str(sale.tax_rate))
    tax_amount = subtotal * tax_rate / Decimal("100")
    total = subtotal - total_discounts + tax_amount

    # 3. Determinar estado inicial
    status = "pending"  # Nueva venta pendiente de pago

    return SaleResponse(
        id="sale-" + str(hash(sale.client_id + str(sale.items))),
        client_id=sale.client_id,
        branch_id=sale.branch_id,
        items=items,
        observations=sale.observations,
        payment_method=sale.payment_method,
        discount_percentage=sale.discount_percentage,
        tax_rate=sale.tax_rate,
        subtotal=subtotal,
        tax_amount=tax_amount,
        total=total,
        status=status,
        sale_date=date.today(),
        created_at=date.today(),
    )


@router.get(
    "/",
    summary="Listar ventas con filtros",
)
async def list_sales(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    client_id: Optional[str] = None,
    branch_id: Optional[str] = None,
    min_total: Optional[float] = None,
    max_total: Optional[float] = None,
    status: Optional[str] = None,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> dict[str, Any]:
    """Listar ventas con filtros opcionales.

    Args:
        start_date: Fecha inicio de consulta.
        end_date: Fecha fin de consulta.
        client_id: Filtrar por cliente.
        branch_id: Filtrar por sucursal.
        min_total: Monto mínimo total.
        max_total: Monto máximo total.
        status: Filtrar por estado.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Lista de ventas coincidentes.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "sales:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver ventas."},
        )

    # 2. En implementación real, consultar BD con filtros
    _ = start_date, end_date, client_id, branch_id, min_total, max_total, status, tools

    sample_sales = [
        {
            "id": "sale-001",
            "client_id": "client-001",
            "branch_id": None,
            "items": [
                {
                    "product_id": "prod-001",
                    "product_name": "Detergente Líquido 1L",
                    "quantity": 2,
                    "unit_price": 3.5,
                    "discount_percentage": 0.0,
                    "total_price": 7.0,
                }
            ],
            "observations": "Venta al cliente preferente",
            "payment_method": "transferencia",
            "discount_percentage": 0.0,
            "tax_rate": 0.12,
            "subtotal": Decimal("7.0"),
            "tax_amount": Decimal("0.84"),
            "total": Decimal("7.84"),
            "status": "paid",
            "sale_date": "2024-01-15",
            "created_at": "2024-01-15",
        },
        {
            "id": "sale-002",
            "client_id": "client-002",
            "branch_id": "branch-01",
            "items": [
                {
                    "product_id": "prod-002",
                    "product_name": "Papel A4 Carta",
                    "quantity": 5,
                    "unit_price": 5.0,
                    "discount_percentage": 0.0,
                    "total_price": 25.0,
                }
            ],
            "observations": "Compra para oficina",
            "payment_method": "efectivo",
            "discount_percentage": 0.0,
            "tax_rate": 0.12,
            "subtotal": Decimal("25.0"),
            "tax_amount": Decimal("3.0"),
            "total": Decimal("28.0"),
            "status": "pending",
            "sale_date": "2024-01-16",
            "created_at": "2024-01-16",
        },
    ]

    return {"sales": sample_sales, "total": len(sample_sales)}


@router.get(
    "/summary",
    response_model=SaleSummary,
    summary="Resumen de ventas periodo",
)
async def sales_summary(
    start_date: date,
    end_date: date,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> SaleSummary:
    """Obtener resumen de ventas para un período.

    Args:
        start_date: Fecha inicio del período.
        end_date: Fecha fin del período.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Resumen estadístico de ventas.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "sales:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver resumen de ventas."},
        )

    # 2. En implementación real, consultar BD y calcular sumas
    _ = start_date, end_date, tools

    # Datos simulados
    return SaleSummary(
        total_sales=15,
        total_revenue=Decimal("285.50"),
        total_discounts=Decimal("12.30"),
        total_tax=Decimal("31.45"),
        average_ticket=Decimal("19.03"),
        items_sold=42,
    )


@router.get(
    "/{sale_id}",
    response_model=SaleResponse,
    summary="Obtener venta por ID",
)
async def get_sale(
    sale_id: str,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> SaleResponse:
    """Obtener una venta por su ID.

    Args:
        sale_id: ID de la venta.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Detalles de la venta especificada.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "sales:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver esta venta."},
        )

    # 2. En implementación real, consultar BD por ID
    return SaleResponse(
        id=sale_id,
        client_id="client-001",
        branch_id=None,
        items=[
            SaleItem(
                product_id="prod-001",
                product_name="Detergente Líquido 1L",
                quantity: 2,
                unit_price: 3.5,
                discount_percentage: 0.0,
                total_price: 7.0,
            )
        ],
        observations: "Venta de prueba",
        payment_method: "transferencia",
        discount_percentage: 0.0,
        tax_rate: 0.12,
        subtotal: Decimal("7.0"),
        tax_amount: Decimal("0.84"),
        total: Decimal("7.84"),
        status: "paid",
        sale_date: date.today(),
        created_at: date.today(),
    )