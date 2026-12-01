"""Interfaz base para proveedores de IA.

Define el contrato que deben cumplir todos los proveedores (cloud y local)
para que el sistema no quede acoplado a uno solo.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from pydantic import BaseModel


class AIResponse(BaseModel):
    """Respuesta estructurada estandarizada de todos los proveedores."""

    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    provider: str
    model: str
    usage: Optional[Dict[str, int]] = None  # tokens, costo, etc.
    generated_at: datetime


class AIProvider(ABC):
    """Proveedor base de IA.

    Subclasses deben implementar:
    - complete(): para prompts de lenguaje natural
    - embed(): para embeddings de texto
    - validate_response(): para validar la estructura de la respuesta
    """

    @abstractmethod
    async def complete(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> AIResponse:
        """Completar un prompt usando el modelo del proveedor.

        Args:
            prompt: El prompt de usuario.
            system: Instrucciones del sistema (opcional).
            temperature: Creatividad (0.0 a 1.0).
            max_tokens: Límite máximo de tokens de salida.

        Returns:
            Respuesta estructurada AIResponse.
        """
        ...  # pragma: no cover

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        """Generar embeddings (vectorización) para un texto.

        Args:
            text: El texto a vectorizar.

        Returns:
            Lista de números de punto flotante que representan el embedding.
        """
        ...  # pragma: no cover

    @abstractmethod
    def validate_response(self, response: dict) -> bool:
        """Validar que la respuesta cruda del proveedor tenga la estructura esperada.

        Args:
            response: Diccionario crudo retornado por el proveedor.

        Returns:
            True si la respuesta es válida, False en caso contrario.
        """
        ...  # pragma: no cover