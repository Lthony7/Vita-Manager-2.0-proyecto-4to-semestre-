"""Esquemas Pydantic para el módulo de Asistente Vitalicia (Vita Assistant).

Definen las peticiones y respuestas de los endpoints del asistente,
incluyendo el contexto empresarial validado, parámetros de consulta,
intención detectada y sugerencias accionables.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date, datetime

from pydantic import BaseModel, Field, validator


# --- Parámetros de petición ---

class AssistantQueryParams(BaseModel):
    """Parámetros para una consulta al asistente vitalicia."""

    query: str = Field(..., description="Pregunta o solicitud del usuario")
    company_id: str = Field(..., description="ID de la empresa autenticada")
    branch_id: Optional[str] = Field(
        default=None, description="ID de sucursal opcional"
    )
    date_range_start: Optional[date] = Field(
        default=None, description="Fecha inicio (YYYY-MM-DD) opcional"
    )
    date_range_end: Optional[date] = Field(
        default=None, description="Fecha fin (YYYY-MM-DD) opcional"
    )
    context: Optional[Dict[str, Any]] = Field(
        default=None, description="Contexto adicional (historial, preferencias)"
    )

    @validator("date_range_end")
    def end_after_start(cls, v: Optional[date], values) -> Optional[date]:
        start = values.default.get("date_range_start") if hasattr(values, "default") else None
        # En tiempo real values vendrá de pydantic; aquí mantenemos la validación
        if hasattr(values, "data"):
            start = values.data.get("date_range_start")
        if v and start and v < start:
            raise ValueError("date_range_end must be >= date_range_start")
        return v


class AssistantContext(BaseModel):
    """Contexto empresarial validado que el asistente utiliza."""

    company_id: str
    company_name: str
    user_role: str = Field(..., description="Rol del usuario: administrator, auditor, owner")
    permissions: List[str]
    branch_id: Optional[str] = None


# --- Intención detectada ---

class IntentInfo(BaseModel):
    """Información sobre la intención detectada en la consulta."""

    intent: str = Field(..., description="Tipo de intención detectada")
    confidence: float = Field(..., ge=0.0, le=1.0, confidence="Nivel de confianza")
    entities: Dict[str, Any] = Field(
        default_factory=dict, description="Entidades extraídas de la consulta"
    )


# --- Sugerencias ---

class AssistantSuggestion(BaseModel):
    """Una sugerencia del asistente (próximo paso, acción recomendada)."""

    id: str
    text: str
    type: str = Field(..., description="Tipo: action, info, question, warning")
    confidence: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Nivel de confianza 0.0 a 1.0"
    )
    metadata: Optional[Dict[str, Any]] = None


# --- Respuestas ---

class AssistantResponse(BaseModel):
    """Respuesta estructurada del asistente vitalicia."""

    response: str = Field(..., description="Texto de la respuesta natural")
    suggestions: List[AssistantSuggestion] = Field(
        default_factory=list, description="Sugerencias accionables"
    )
    data: Optional[Dict[str, Any]] = None  # Datos estructurados si los hay
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Metadatos adicionales"
    )
    generated_at: datetime = Field(
        default_factory=datetime.now, description="Marca de tiempo de generación"
    )


# --- Herramientas disponibles ---

class AvailableTool(BaseModel):
    """Resumen de una herramienta disponible para el asistente."""

    name: str = Field(..., description="Nombre de la herramienta")
    description: str = Field(..., description="Descripción del propósito de la herramienta")
    parameters: Dict[str, Any] = Field(
        ..., description="Esquema Pydantic o diccionario de parámetros esperados"
    )
    example_usage: Optional[str] = Field(
        default=None, description="Ejemplo de uso de la herramienta"
    )


class AssistantCapabilities(BaseModel):
    """Capacidades del asistente para el contexto actual."""

    available_tools: List[AvailableTool] = Field(
        default_factory=list, description="Herramientas disponibles"
    )
    modules_enabled: List[str] = Field(
        default_factory=list, description="Módulos activados para esta empresa"
    )
    data_range_supported: bool = Field(
        default=False, description="Si el contexto incluye rango de fechas"
    )
    max_suggestions: int = Field(
        default=5, ge=1, le=10, description="Número máximo de sugerencias"
    )


# --- Tipos de intención (para referencia) ---

class IntentType:
    """Tipos de intención soportados por Vita Assistant."""

    SALES_QUERY = "sales_query"  # Consultas sobre ventas
    INVENTORY_QUERY = "inventory_query"  # Consultas sobre inventario
    FINANCIAL_QUERY = "financial_query"  # Consultas financieras
    GENERAL_HELP = "general_help"  # Ayuda general
    PRODUCT_INFO = "product_info"  # Información de producto
    CLIENT_INFO = "client_info"  # Información de cliente


# --- Configuración del asistente ---

class AssistantConfig(BaseModel):
    """Configuración del asistente vitalicia."""

    name: str = "Vita Assistant"
    version: str = "0.1.0"
    max_context_length: int = 1000
    enable_suggestions: bool = True
    suggest_modules: List[str] = Field(
        default_factory=lambda: ["clients", "catalog", "inventory", "sales", "purchases", "cash", "expenses", "reports"]
    )