"""Esquemas Pydantic para el módulo de Clientes.

Gestión de información de clientes, contactos y relaciones comerciales.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date

from pydantic import BaseModel, Field, validator


class ClientCreate(BaseModel):
    """Solicitud para crear un nuevo cliente."""

    name: str = Field(..., description="Nombre del cliente")
    ruc: str = Field(
        ..., description="RUC del cliente (Ecuador, 13 dígitos)"
    )
    company_name: Optional[str] = Field(
        default=None, description="Nombre de la empresa representada"
    )
    email: Optional[str] = Field(
        default=None, description="Correo electrónico de contacto"
    )
    phone: Optional[str] = Field(
        default=None, description="Número de teléfono de contacto"
    )
    address: Optional[str] = Field(
        default=None, description="Dirección del cliente"
    )
    city: Optional[str] = Field(
        default=None, description="Ciudad"
    )
    state: Optional[str] = Field(
        default=None, description="Estado o provincia"
    )
    postal_code: Optional[str] = Field(
        default=None, description="Código postal"
    )
    country: Optional[str] = Field(
        default="Ecuador", description="País"
    )
    active: bool = Field(default=True, description="Si el cliente está activo")

    @validator("ruc")
    def ruc_must_have_13_digits(cls, v: str) -> str:
        if len(v) != 13:
            raise ValueError("RUC debe tener exactamente 13 dígitos")
        return v


class ClientUpdate(BaseModel):
    """Solicitud para actualizar un cliente."""

    name: Optional[str] = Field(default=None, description="Nombre del cliente")
    email: Optional[str] = Field(
        default=None, description="Correo electrónico"
    )
    phone: Optional[str] = Field(
        default=None, description="Teléfono"
    )
    address: Optional[str] = Field(
        default=None, description="Dirección"
    )
    city: Optional[str] = Field(default=None, description="Ciudad")
    state: Optional[str] = Field(default=None, description="Estado")
    postal_code: Optional[str] = Field(
        default=None, description="Código postal"
    )
    country: Optional[str] = Field(default=None, description="País")
    active: Optional[bool] = Field(default=None, description="Estado activo")


class ClientResponse(BaseModel):
    """Respuesta con información de cliente."""

    id: str
    name: str
    ruc: str
    company_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = "Ecuador"
    active: bool
    created_at: date
    updated_at: Optional[date] = None

    class Config:
        from_attributes = True


class ClientSearchParams(BaseModel):
    """Parámetros de búsqueda de clientes."""

    name: Optional[str] = Field(
        default=None, description="Filtrar por nombre"
    )
    ruc: Optional[str] = Field(
        default=None, description="Filtrar por RUC"
    )
    city: Optional[str] = Field(
        default=None, description="Filtrar por ciudad"
    )
    active: Optional[bool] = Field(
        default=None, description="Filtrar por estado activo"
    )