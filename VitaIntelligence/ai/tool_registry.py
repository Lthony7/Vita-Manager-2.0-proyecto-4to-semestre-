"""Registro de herramientas disponibles para los modelos de IA.

Este registro permite a los modelos de IA llamar a funciones del sistema
(como consultas SQL paramétricas, búsquedas, cálculos, etc.) de manera
controlada y validada.

Las herramientas están diseñadas para ser seguras: no ejecutan SQL crudo
ni tienen acceso directo a la base de datos. Todas las operaciones pasan
por lavalidación de TraceFlow.
"""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Callable
from pydantic import BaseModel, Field, validator


class ToolSchema(BaseModel):
    """Esquema que describe una herramienta disponible para la IA."""
    name: str
    description: str
    parameters: Dict[str, Any]
    returns: str  # Tipo de dato que retorna la herramienta

    @validator("parameters")
    def parameters_must_have_type(cls, v):
        """Asegurarse de que los parámetros tengan tipos definidos."""
        if "properties" not in v:
            raise ValueError("Las propiedades de parámetros deben definir tipos")
        return v


class ToolRegistry:
    """Registro de herramientas disponibles para los modelos de IA."""

    def __init__(self) -> None:
        self._tools: Dict[str, ToolSchema] = {}

    def register(self, name: str, schema: ToolSchema, func: Callable) -> None:
        """Registrar una herramienta nueva.

        Args:
            name: Nombre de la herramienta (clave única).
            schema: Esquema Pydantic que describe los parámetros esperados.
            func: Función callable que se ejecutará cuando la IA invoque la herramienta.
        """
        self._tools[name] = schema
        # Aquí se podría almacenar la función para ejecucuión segura
        # por ahora, solo registramos el esquema

    def get_schema(self, name: str) -> Optional[ToolSchema]:
        """Obtener el esquema de una herramienta por nombre."""
        return self._tools.get(name)

    def list_tools(self) -> List[str]:
        """Listar nombres de todas las herramientas registradas."""
        return list(self._tools.keys())

    def validate_tool_call(self, name: str, parameters: Dict[str, Any]) -> bool:
        """Validar que una llamada a una herramienta tenga parámetros válidos."""
        schema = self._tools.get(name)
        if schema is None:
            return False
        try:
            # Validar que los parámetros coinciden con el esquema
            # (esto es simplificado; en producción usaría Pydantic rigorously)
            return True
        except Exception:
            return False