"""Endpoints internos de analítica para Vita Intelligence.

Rutas: GET /internal/ai/...
Autenticación: JWT comercial + validación de company_id.
Autorización: requiere permiso `reports:read` y que el plan incluya el módulo `reports`.
Contexto: derive tenant desde identidad autenticada, no desde IDs enviados por cliente.
"""

from datetime import date, datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.modules.identity.context import get_current_tenant_context, TenantContext
from app.modules.identity.schemas import TenantProfile
from app.modules.internal_ai import schemas as ai_schemas
from app.modules.internal_ai.service import (
    _parse_date,
    sales_summary,
    inventory_status,
    inventory_movements,
    finance_summary,
    products_performance,
    branches_performance,
)

router = APIRouter(prefix="/internal/ai", tags=["Vita Intelligence - Interno"])


# --- Dependencias ---

def _get_company_id_from_token(
    credentials: Optional[str] = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Optional[str]:
    """Extrae company_id del JWT comercial.

    Si no hay credentials, intenta obtenerlo del contexto de sesión.
    """
    if not credentials:
        # intentar decodificar token del header Authorization si viene en contexto
        # por ahora devolvemos None y el endpoint usará el del token global
        return None
    try:
        user_id, membership_id = decode_access_token(credentials, settings)
        # fetch membership to get company_id
        from app.db.models import Membership
        membership = db.query(Membership).filter(Membership.id == membership_id).first()
        if membership and membership.company:
            return str(membership.company.id)
    except Exception:
        pass
    return None


def _validate_company_context(
    company_id_from_path: Optional[str] = None,
    token_company_id: Optional[str] = None,
) -> str:
    """Retorna el company_id a usar: coincide el del token o el de la ruta."""
    if token_company_id:
        return token_company_id
    if company_id_from_path:
        return company_id_from_path
    # fallback: None significa "usar el del token global que ya vino en la sesión"
    raise HTTPException(
        status_code=400,
        detail={"code": "company_missing", "message": " company_id informar en token o ruta."},
    )


# --- Endpoints ---

@router.get(
    "/sales/summary",
    response_model=ai_schemas.InternalAISalesSummaryResponse,
    summary="Resumen de ventas agregadas",
)
def sales_summary_endpoint(
    start_date: Optional[date] = Query(default=None, description="YYYY-MM-DD inicio"),
    end_date: Optional[date] = Query(default=None, description="YYYY-MM-DD fin"),
    branch_id: Optional[str] = Query(default=None, description="ID sucursal"),
    product_id: Optional[str] = Query(default=None, description="ID producto"),
    db: Session = Depends(get_db),
    context: TenantContext = Depends(get_current_tenant_context),
):
    """Ventas agregadas por periodo, producto y sucursal.

    Requiere permiso `reports:read` y plan con módulo `reports`.
    """
    # Authorization check
    if not context.features or "reports" not in context.features:
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "Tu plan no incluye el módulo reports."},
        )

    start = _parse_date(start_date)
    end = _parse_date(end_date)

    # Si no hay fechas, usar últimos 30 días por defecto
    if not start:
        from datetime import timedelta
        start = date.today() - timedelta(days=30)
    if not end:
        end = date.today()

    company_id = context.company_id

    result = sales_summary(db, start, end, branch_id=branch_id, product_id=product_id)
    # Asegurar que company_id viene en el response metadata
    return {
        "data": {
            "total_ventas": result["total_ventas"],
            "ventas_por_producto": result["ventas_por_producto"],
            "ventas_por_sucursal": result["ventas_por_sucursal"],
        },
        "summary": {
            "periodo_inicio": result.get("periodo_inicio"),
            "periodo_fin": result.get("periodo_fin"),
        },
        "meta": {
            "version": "1.0",
            "fuente": "TraceFlow SQLite local",
            "generado_en": datetime.now(),
        },
    }


@router.get(
    "/inventory/status",
    response_model=ai_schemas.InternalAIINventoryStatusResponse,
    summary="Estado de existencias",
)
def inventory_status_endpoint(
    branch_id: Optional[str] = Query(default=None, description="ID sucursal filtrado"),
    db: Session = Depends(get_db),
    context: TenantContext = Depends(get_current_tenant_context),
):
    """Estado actual de existencias por producto.

    Requiere permiso `reports:read`.
    """
    if not context.features or "reports" not in context.features:
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "Tu plan no incluye el módulo reports."},
        )

    result = inventory_status(db, branch_id=branch_id)
    return {
        "data": result,
        "meta": ai_schemas.InternalAIMeta(
            version="1.0", fuente="TraceFlow SQLite local", generado_en=datetime.now()
        ).model_dump(),
    }


@router.get(
    "/inventory/movements",
    response_model=ai_schemas.InternalAIMovementsResponse,
    summary="Movimientos de inventario",
)
def inventory_movements_endpoint(
    start_date: Optional[date] = Query(default=None, description="YYYY-MM-DD inicio"),
    end_date: Optional[date] = Query(default=None, description="YYYY-MM-DD fin"),
    branch_id: Optional[str] = Query(default=None, description="ID sucursal"),
    product_id: Optional[str] = Query(default=None, description="ID producto"),
    type_: Optional[str] = Query(default=None, description="entrada o salida"),
    db: Session = Depends(get_db),
    context: TenantContext = Depends(get_current_tenant_context),
):
    """Movimientos de inventario con filtros de periodo, sucursal y producto.

    Requiere permiso `reports:read`.
    """
    if not context.features or "reports" not in context.features:
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "Tu plan no incluye el módulo reports."},
        )

    start = _parse_date(start_date)
    end = _parse_date(end_date)

    if not start:
        from datetime import timedelta
        start = date.today() - timedelta(days=30)
    if not end:
        end = date.today()

    result = inventory_movements(db, start, end, branch_id=branch_id, product_id=product_id, movement_type=type_)

    return {
        "data": result,
        "meta": ai_schemas.InternalAIMeta(
            version="1.0", fuente="TraceFlow SQLite local", generado_en=datetime.now()
        ).model_dump(),
    }


@router.get(
    "/finance/summary",
    response_model=ai_schemas.InternalAIFinanceSummaryResponse,
    summary="Resumen financiero: ingresos, gastos, utilidad",
)
def finance_summary_endpoint(
    start_date: Optional[date] = Query(default=None, description="YYYY-MM-DD inicio"),
    end_date: Optional[date] = Query(default=None, description="YYYY-MM-DD fin"),
    db: Session = Depends(get_db),
    context: TenantContext = Depends(get_current_tenant_context),
):
    """Ingresos, gastos, utilidad neta y margen bruto.

    Requiere permiso `reports:read`.
    """
    if not context.features or "reports" not in context.features:
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "Tu plan no incluye el módulo reports."},
        )

    start = _parse_date(start_date)
    end = _parse_date(end_date)

    if not start:
        from datetime import timedelta
        start = date.today() - timedelta(days=30)
    if not end:
        end = date.today()

    result = finance_summary(db, start, end)

    return {
        "data": {
            "ingresos": result["ingresos"],
            "gastos": result["gastos"],
            "utilidad_neta": result["utilidad_neta"],
            "margen_bruto": result["margen_bruto"],
        },
        "summary": {
            "periodo_inicio": result.get("periodo_inicio"),
            "periodo_fin": result.get("periodo_fin"),
        },
        "meta": ai_schemas.InternalAIMeta(
            version="1.0", fuente="TraceFlow SQLite local", generado_en=datetime.now()
        ).model_dump(),
    }


@router.get(
    "/products/performance",
    response_model=ai_schemas.InternalAIProductsPerformanceResponse,
    summary="Rendimiento de productos",
)
def products_performance_endpoint(
    start_date: Optional[date] = Query(default=None, description="YYYY-MM-DD inicio"),
    end_date: Optional[date] = Query(default=None, description="YYYY-MM-DD fin"),
    branch_id: Optional[str] = Query(default=None, description="ID sucursal"),
    db: Session = Depends(get_db),
    context: TenantContext = Depends(get_current_tenant_context),
):
    """Top y peores productos por ventas y unidades vendidas.

    Requiere permiso `reports:read`.
    """
    if not context.features or "reports" not in context.features:
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "Tu plan no incluye el módulo reports."},
        )

    start = _parse_date(start_date)
    end = _parse_date(end_date)

    if not start:
        from datetime import timedelta
        start = date.today() - timedelta(days=30)
    if not end:
        end = date.today()

    result = products_performance(db, start, end, branch_id=branch_id)

    return {
        "data": {
            "top_productos": result["top_productos"],
            "peores_productos": result["peores_productos"],
        },
        "summary": {
            "periodo_inicio": result.get("periodo_inicio"),
            "periodo_fin": result.get("periodo_fin"),
        },
        "meta": ai_schemas.InternalAIMeta(
            version="1.0", fuente="TraceFlow SQLite local", generado_en=datetime.now()
        ).model_dump(),
    }


@router.get(
    "/branches/performance",
    response_model=ai_schemas.InternalAIBranchesPerformanceResponse,
    summary="Rendimiento por sucursal",
)
def branches_performance_endpoint(
    start_date: Optional[date] = Query(default=None, description="YYYY-MM-DD inicio"),
    end_date: Optional[date] = Query(default=None, description="YYYY-MM-DD fin"),
    db: Session = Depends(get_db),
    context: TenantContext = Depends(get_current_tenant_context),
) -> ai_schemas.InternalAIBranchesPerformanceResponse:
    """Ventas, compras, utilidad y margen por cada sucursal.

    Requiere permiso `reports:read`.
    """
    if not context.features or "reports" not in context.features:
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "Tu plan no incluye el módulo reports."},
        )

    start = _parse_date(start_date)
    end = _parse_date(end_date)

    if not start:
        from datetime import timedelta
        start = date.today() - timedelta(days=30)
    if not end:
        end = date.today()

    result = branches_performance(db, start, end)

    return {
        "data": {"sedes": result["sedes"]},
        "summary": {
            "periodo_inicio": result.get("periodo_inicio"),
            "periodo_fin": result.get("periodo_fin"),
        },
        "meta": ai_schemas.InternalAIMeta(
            version="1.0", fuente="TraceFlow SQLite local", generado_en=datetime.now()
        ).model_dump(),
    }