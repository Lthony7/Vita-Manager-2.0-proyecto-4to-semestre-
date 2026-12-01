"""Router de endpoints para el módulo de Reportes.

Proporciona endpoints para generar diversos reportes comerciales,
financieros y operativos con filtros por período, empresa y sucursal.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.reports.schemas import (
    ReportRequest,
    ReportSummary,
    SalesReportData,
    PurchasesReportData,
    CashReportData,
    InventoryReportData,
    ClientReportData,
    ReportResponse,
)

from ai.tool_registry import ToolRegistry

router = APIRouter(prefix="/reports", tags=["reports"])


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
    response_model=ReportResponse,
    summary="Generar reporte comercial",
)
async def generate_report(
    request: ReportRequest,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ReportResponse:
    """Generar un reporte comercial para un período y tipo especificados.

    Args:
        request: Parámetros del reporte (tipo, fechas, empresa, etc.).
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Respuesta con el reorte generado en el formato solicitado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "reports:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para generar reportes."},
        )

    # 2. Validar fechas
    if request.end_date < request.start_date:
        raise HTTPException(
            status_code=400,
            detail={"code": "invalid_date_range", "message": "end_date must be >= start_date"},
        )

    # 3. Generar datos según el tipo de reporte
    report_type = request.report_type
    start_date = request.start_date
    end_date = request.end_date
    company_id = request.company_id

    # Datos simulados por ahora (en implementación real, consultar BD)
    _ = company_id, tools

    if report_type == "sales":
        data = SalesReportData(
            total_sales=15,
            total_revenue=Decimal("285.50"),
            total_discounts=Decimal("12.30"),
            total_tax=Decimal("31.45"),
            average_ticket=Decimal("19.03"),
            items_sold=42,
            by_product=[
                {"product_id": "prod-001", "product_name": "Detergente Líquido 1L", "revenue": Decimal("35.0"), "quantity": 10},
                {"product_id": "prod-002", "product_name": "Papel A4 Carta", "revenue": Decimal("25.0"), "quantity": 5},
            ],
            by_day=[
                {"date": "2024-01-15", "sales": 2, "revenue": Decimal("15.60")},
                {"date": "2024-01-16", "sales": 3, "revenue": Decimal("28.50")},
            ],
        )
    elif report_type == "purchases":
        data = PurchasesReportData(
            total_purchases=8,
            total_cost=Decimal("145.60"),
            total_discounts=Decimal("5.20"),
            total_tax=Decimal("15.30"),
            average_ticket=Decimal("18.20"),
        )
    elif report_type == "cash":
        data = CashReportData(
            opening_balance=Decimal("500.00"),
            total_entries=Decimal("3500.00"),
            total_exits=Decimal("2800.00"),
            closing_balance=Decimal("1200.00"),
            net_change=Decimal("-200.00"),
        )
    elif report_type == "inventory":
        data = InventoryReportData(
            total_products=15,
            low_stock_products=3,
            out_of_stock_products=1,
            total_value=Decimal("1250.00"),
            by_category=[
                {"category": "Productos de Limpieza", "products": 5, "value": Decimal("350.0")},
                {"category": "Productos de Oficina", "products": 10, "value": Decimal("900.0")},
            ],
        )
    elif report_type == "clients":
        data = ClientReportData(
            total_clients=45,
            active_clients=38,
            new_clients_period=5,
            by_city=[
                {"city": "Quito", "clients": 20},
                {"city": "Guayaquil", "clients": 15},
                {"city": " Cuenca", "clients": 10},
            ],
        )
    else:
        data = {
            "total_records": 0,
            "period_start": start_date.isoformat(),
            "period_end": end_date.isoformat(),
            "company_id": company_id,
        }

    summary = ReportSummary(
        total_records=getattr(data, 'total_records', 0),
        period_start=start_date,
        period_end=end_date,
        company_id=company_id,
        generated_at=date.today(),
    )

    return ReportResponse(
        report_id=f"report-{hash(str(request)) % 100000:05d}",
        report_type=report_type,
        summary=summary,
        data=data.model_dump() if hasattr(data, 'model_dump') else data,
        format=request.format,
        generated_at=date.today(),
    )


@router.get(
    "/{report_id}",
    response_model=ReportResponse,
    summary="Obtener reporte por ID",
)
async def get_report(
    report_id: str,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ReportResponse:
    """Obtener un reporte por su ID.

    Args:
        report_id: ID del reporte.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Detalles del reporte especificado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "reports:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver este reporte."},
        )

    # 2. En implementación real, consultar BD por ID
    from datetime import date

    return ReportResponse(
        report_id=report_id,
        report_type="sales",
        summary=ReportSummary(
            total_records=0,
            period_start=date.today(),
            period_end=date.today(),
            company_id="",
            generated_at=date.today(),
        ),
        data={},
        format="json",
        generated_at=date.today(),
    )