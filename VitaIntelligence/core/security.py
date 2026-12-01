"""Validación de tokens y permisos contra TraceFlow.

Vita Intelligence valida los tokens JWT utilizando la configuración y
endpoints de TraceFlow. No crea un sistema paralelo de usuarios comerciales;
todos los datos empresariales se derivan del token validado.
"""

from __future__ import annotations

from typing import Optional, Dict, Any, List

from jose import jwt, JWTError
from pydantic import BaseModel, Field

from core.config import settings


class TokenData(BaseModel):
    """Datos extraídos y validados de un token JWT comercial."""
    user_id: str
    membership_id: str
    company_id: str
    role: str
    permissions: List[str]
    exp: int  # expiración (timestamp Unix)


class AuthResult(BaseModel):
    """Resultado de lavalidación de un token."""
    valid: bool
    token_data: Optional[TokenData] = None
    error_code: Optional[str] = None
    error_message: Optional[str] = None


class TraceFlowTokenValidator:
    """Validador de tokens JWT provenientes de TraceFlow.

    Responsabilidades:
    - Decodificar y verificar la firma del JWT.
    - Extraer el company_id y los permisos del token.
    - Verificar que el token no esté expirado.
    - Mapear los permisos a módulos internos de Vita Intelligence.
    """

    @staticmethod
    def decode_token(token: str) -> Optional[TokenData]:
        """Decodificar un token JWT y devolver los datos estructurados.

        Args:
            token: String del token JWT (sin prefijo "Bearer ").

        Returns:
            TokenData con los datos extraídos, o None si el token es inválido.
        """
        try:
            # Decodificar usando la clave pública de TraceFlow
            # En producción, esta clave debería obtenerse de la configuración
            payload = jwt.decode(
                token,
                settings.TRACEFLOW_JWT_PUBLIC_KEY,
                algorithms=["RS256"],
                audience="vita_intelligence",
            )

            # Extraer campos críticos
            token_data = TokenData(
                user_id=str(payload.get("sub", "")),
                membership_id=str(payload.get("membership_id", "")),
                company_id=str(payload.get("company_id", "")),
                role=str(payload.get("role", "")),
                permissions=payload.get("permissions", []),
                exp=int(payload.get("exp", 0)),
            )
            return token_data

        except JWTError as e:
            # Log el error en structlog estructurado
            return None
        except Exception as e:
            # Cualquier otro error inesperado
            return None

    @staticmethod
    def validate_company_access(token_data: TokenData, allowed_companies: List[str]) -> bool:
        """Verificar que el token pertenezca a una empresa autorizada."""
        return token_data.company_id in allowed_companies

    @staticmethod
    def has_permission(token_data: TokenData, required_permission: str) -> bool:
        """Verificar si el token tiene un permiso específico.

        Args:
            token_data: Datos del token decodificado.
            required_permission: Nombre del permiso necesario (ej. "reports:read").

        Returns:
            True si el token tiene el permiso, False en caso contrario.
        """
        return required_permission in token_data.permissions

    @staticmethod
    def validate_token_header(authorization: str) -> Optional[TokenData]:
        """Extraer y validar el token del header de autorización.

        Args:
            authorization: Valor del header Authorization (ej. "Bearer <token>").

        Returns:
            TokenData si el token es válido, None en caso contrario.
        """
        if not authorization or not authorization.startswith("Bearer "):
            return None

        token = authorization[len("Bearer "):].strip()
        return TraceFlowTokenValidator.decode_token(token)