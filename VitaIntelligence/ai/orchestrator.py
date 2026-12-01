"""Orquestador de prompts y routing de modelos.

Decide qué proveedor usar y en qué orden, basándose en disponibilidad,
costo y tipo de tarea. Permite añadir nuevos proveedores sin modificar
la lógica central.
"""

from __future__ import annotations

from typing import Optional, Dict, Any, List

from ai.providers.base import AIProvider, AIResponse


class Orchestrator:
    """Orquestador de proveedores de IA.

    Responsabilidades:
    - Mantener un registro de proveedores disponibles.
    - Seleccionar el proveedor más adecuado para una tarea dada.
    - Reintentar con proveedores alternativos si falla el primero.
    - Consolidar respuestas en el formato AIResponse estándar.
    """

    def __init__(self, providers: Optional[List[AIProvider]] = None) -> None:
        self.providers: List[AIProvider] = providers or []
        self._provider_index: Dict[str, int] = {
            provider.__class__.__name__: idx for idx, provider in enumerate(self.providers)
        }

    def register_provider(self, provider: AIProvider) -> None:
        """Añadir un proveedor al orquestador."""
        self.providers.append(provider)
        self._provider_index[provider.__class__.__name__] = len(self.providers) - 1

    async def complete(
        self,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        preferred_provider: Optional[str] = None,
    ) -> AIResponse:
        """Intentar completar un prompt usando la secuencia de proveedores."""

        # Determinar qué proveedores probar
        providers_to_try = self._get_providers(preferred_provider)

        last_error: Optional[Exception] = None

        for provider in providers_to_try:
            try:
                response = await provider.complete(
                    prompt=prompt,
                    system=system,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                # Validar la respuesta
                if provider.validate_response(response.model_dump()):
                    return response
                else:
                    # Si la validación falla, tratar como error y pasar al siguiente
                    last_error = ValueError("Respuesta del proveedor no válida")
            except Exception as e:
                last_error = e
                # Continuar con el siguiente proveedor

        # Si llegamos aquí, todos los proveedores fallaron
        raise RuntimeError(
            f"Todos los proveedores de IA fallaron. Error último: {last_error}"
        )

    def _get_providers(self, preferred_provider: Optional[str] = None) -> List[AIProvider]:
        """Determinar qué proveedores probar, en orden."""

        if preferred_provider:
            # Probar el proveedor preferido primero, luego el resto
            preferred = [
                p for p in self.providers if p.__class__.__name__ == preferred_provider
            ]
            others = [p for p in self.providers if p.__class__.__name__ != preferred_provider]
            return preferred + others
        return self.providers