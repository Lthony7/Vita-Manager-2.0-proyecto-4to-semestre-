"""Motor de automatización para Vita Automation.

Implementa tres niveles:
- Informativo: alertas y reportes.
- Asistido: propuestas y borradores.
- Autorizado: ejecución de acciones aprobadas por TraceFlow.

No permitir compras automáticas, ajustes de inventario ni movimientos financieros
autónomos en la primera versión. Todas las propuestas deben registrar empresa,
sucursal, usuario, contenido, permisos, aprobación, expiración y resultado.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date, datetime, timedelta
from decimal import Decimal

from modules.automation.schemas import (
    AutomationTrigger,
    AvailableFlow,
    AutomationFlow,
    AutomationStatus,
    AutomationResponse,
    AutomationCapabilities,
)

# Configuración por defecto
DEFAULT_EXPIRATION_HOURS = 24
MAX_CONCURRENT = 5


class AutomationEngine:
    """Motor de ejecución de flujos de trabajo automatizados.

    Gestiona el ciclo de vida de las propuestas:
    1. Generación (nivel asistido)
    2. Validación y aprobación (nivel autorizado)
    3. Ejecución (nivel autorizado)
    4. Registro y auditoría
    """

    def __init__(self) -> None:
        # Almacenamiento en memoria (en producción usaría BD + Redis)
        self._proposals: Dict[str, Dict[str, Any]] = {}
        self._flows: Dict[str, AutomationFlow] = {}
        self._execution_log: List[Dict[str, Any]] = []

    # ---------- Nivel Informativo ----------
    def generate_informative_alert(
        self,
        flow_name: str,
        company_id: str,
        branch_id: Optional[str],
        parameters: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Nivel Informativo: generar alerta o reporte.

        No requiere aprobación, solo devuelve información.
        """
        proposal_id = f"informative_{flow_name}_{company_id}_{datetime.now().timestamp()}"
        proposal = {
            "proposal_id": proposal_id,
            "level": "informative",
            "flow_name": flow_name,
            "company_id": company_id,
            "branch_id": branch_id,
            "parameters": parameters,
            "status": "approved",  # Nivel informativo: aprobado automáticamente
            "created_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(hours=DEFAULT_EXPIRATION_HOURS),
            "approved_by": "system",
            "action_taken": "alert_generated",
        }
        self._proposals[proposal_id] = proposal
        return {
            "proposal_id": proposal_id,
            "level": "informative",
            "message": f"Alerta informativa generada para el flujo '{flow_name}'",
            "data": proposal,
        }

    # ---------- Nivel Asistido ----------
    def generate_assisted_proposal(
        self,
        flow_name: str,
        company_id: str,
        branch_id: Optional[str],
        parameters: Dict[str, Any],
        requested_by: str,
    ) -> Dict[str, Any]:
        """Nivel Asistido: generar propuesta con borrador.

        Requiere aprobación antes de ejecutarse. El usuario o un admin
        debe aprobar antes de que se ejecute cualquier acción.
        """
        proposal_id = f"assisted_{flow_name}_{company_id}_{datetime.now().timestamp()}"
        proposal = {
            "proposal_id": proposal_id,
            "level": "assisted",
            "flow_name": flow_name,
            "company_id": company_id,
            "branch_id": branch_id,
            "parameters": parameters,
            "status": "pending_approval",
            "created_at": datetime.now(),
            "expires_at": datetime.now() + timedelta(hours=DEFAULT_EXPIRATION_HOURS),
            "requested_by": requested_by,
            "action_taken": "pending",
        }
        self._proposals[proposal_id] = proposal
        return {
            "proposal_id": proposal_id,
            "level": "assisted",
            "message": f"Propuesta asistida generada para el flujo '{flow_name}'",
            "data": proposal,
            "requires_approval": True,
        }

    # ---------- Nivel Autorizado ----------
    def approve_proposal(self, proposal_id: str, approved_by: str) -> Dict[str, Any]:
        """Autorizar una propuesta para su ejecución.

        Marca la propuesta como aprobada y la pone en cola para ejecución.
        """
        if proposal_id not in self._proposals:
            return {"error": "propuesta no encontrada"}

        proposal = self._proposals[proposal_id]
        proposal["status"] = "approved"
        proposal["approved_by"] = approved_by
        proposal["approved_at"] = datetime.now()
        return {
            "proposal_id": proposal_id,
            "level": "authorized",
            "message": "Propuesta aprobada y lista para ejecución",
            "data": proposal,
        }

    def execute_authorized_proposal(self, proposal_id: str) -> Dict[str, Any]:
        """Ejecutar una propuesta autorizada.

        En una implementación real, esto ejecutaría los pasos definidos
        en el flujo de trabajo. En esta primera versión, solo registra
        la ejecución y retorna el resultado (sin compras automáticas,
        ajustes de inventario ni movimientos financieros autónomos).
        """
        if proposal_id not in self._proposals:
            return {"error": "propuesta no encontrada"}

        proposal = self._proposals[proposal_id]
        if proposal["level"] != "authorized":
            return {"error": "propuesta no autorizada"}

        # Marcar como ejecutado
        proposal["status"] = "executed"
        proposal["executed_at"] = datetime.now()
        proposal["execution_result"] = "simulated_success"

        # Registrar en el log de ejecución
        self._execution_log.append({
            "proposal_id": proposal_id,
            "flow_name": proposal["flow_name"],
            "company_id": proposal["company_id"],
            "executed_at": proposal["executed_at"],
            "result": "simulated_success",
            "no_autonomous_actions": True,  # Cumplir regla: sin acciones autónomas
        })

        return {
            "proposal_id": proposal_id,
            "level": "authorized",
            "message": "Flujo de trabajo ejecutado exitosamente (modo simulado)",
            "data": {
                "executed_at": proposal["executed_at"],
                "result": "simulated_success",
                "note": "En producción esto ejecutaría los pasos del flujo real",
            },
        }

    # ---------- Gestión de Flujos ----------
    def register_flow(self, flow: AutomationFlow) -> None:
        """Registrar un nuevo flujo de trabajo disponible."""
        self._flows[flow.id] = flow

    def list_flows(self) -> List[AvailableFlow]:
        """Listar flujos de trabajo disponibles."""
        return [
            AvailableFlow(
                id=flow.id,
                name=flow.name,
                description=flow.description,
                enabled=flow.enabled,
                last_execution=flow.created_at,
            )
            for flow in self._flows.values()
        ]

    def get_flow_status(self, flow_id: str) -> Optional[AutomationStatus]:
        """Obtener estado de un flujo específico."""
        flow = self._flows.get(flow_id)
        if not flow:
            return None
        return AutomationStatus(
            flow_id=flow.id,
            flow_name=flow.name,
            enabled=flow.enabled,
            last_execution=flow.created_at,
            next_execution=None,
            status="idle",
        )

    # ---------- Getters ----------
    def get_proposal(self, proposal_id: str) -> Optional[Dict[str, Any]]:
        """Obtener detalles de una propuesta."""
        return self._proposals.get(proposal_id)

    def list_proposals(
        self,
        company_id: Optional[str] = None,
        level: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Listar propuestas filtradas por empresa y/o nivel."""
        proposals = list(self._proposals.values())
        if company_id:
            proposals = [p for p in proposals if p.get("company_id") == company_id]
        if level:
            proposals = [p for p in proposals if p.get("level") == level]
        return proposals

    def get_engine_stats(self) -> Dict[str, Any]:
        """Estadísticas del motor de automatización."""
        total = len(self._proposals)
        by_level = {}
        for proposal in self._proposals:
            lvl = proposal.get("level", "unknown")
            by_level[lvl] = by_level.get(lvl, 0) + 1
        return {
            "total_proposals": total,
            "by_level": by_level,
            "total_executions": len(self._execution_log),
            "max_concurrent": MAX_CONCURRENT,
        }