"""Esquemas Pydantic para el Motor de Automatización Vita Automation.

Define las estructuras para flujos de trabajo, triggers, status y propuestas.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date, datetime

from pydantic import BaseModel, Field, validator


# --- Trigger ---

class AutomationTrigger(BaseModel):
    """Solicitud para trigger un flujo de trabajo automatizado."""

    flow_name: str = Field(..., description="Nombre del flujo de trabajo")
    company_id: str = Field(..., description="ID de la empresa autenticada")
    branch_id: Optional[str] = Field(
        default=None, description="ID de sucursal opcional"
    )
    parameters: Dict[str, Any] = Field(
        default_factory=dict, description="Parámetros adicionales del flujo"
    )
    immediate: bool = Field(
        default=False, description="Ejecutar inmediatamente vs. programado"
    )
    expiration_hours: Optional[int] = Field(
        default=None, ge=1, description="Horas hasta la expiración de la propuesta"
    )

    @validator("flow_name")
    def flow_name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("flow_name no puede estar vacío")
        return v


class AvailableFlow(BaseModel):
    """Resumen de un flujo de trabajo disponible."""

    id: str
    name: str
    description: str
    enabled: bool
    last_execution: Optional[datetime] = None


# --- Flow Definition ---

class AutomationFlow(BaseModel):
    """Definición de un flujo de trabajo automatizado."""

    id: str
    name: str
    description: str
    trigger_type: str = Field(..., description="Tipo: 'scheduled', 'event-driven', 'manual'")
    schedule_cron: Optional[str] = Field(
        default=None, description="Expresión cron para programación"
    )
    enabled: bool = Field(default=True, description="Si el flujo está activo")
    steps: List[Dict[str, Any]] = Field(
        default_factory=list, description="Pasos del flujo de trabajo"
    )
    created_at: datetime
    created_by: str


# --- Status ---

class AutomationStatus(BaseModel):
    """Estado actual de un flujo de trabajo."""

    flow_id: str
    flow_name: str
    enabled: bool
    last_execution: Optional[datetime] = None
    next_execution: Optional[datetime] = None
    status: str = Field(
        default="idle",
        description="Estado: 'idle', 'running', 'paused', 'error'",
    )


# --- Proposal/Response ---

class AutomationResponse(BaseModel):
    """Respuesta de una operación de automatización."""

    success: bool
    proposal_id: str
    message: str
    data: Optional[Dict[str, Any]] = None


# --- Capabilities ---

class AutomationCapabilities(BaseModel):
    """Capacidades del módulo de automatización."""

    scheduled_triggers: bool = True
    event_driven: bool = True
    manual_triggers: bool = True
    multi_company: bool = True
    audit_logging: bool = True
    max_concurrent_executions: int = Field(default=5, ge=1)