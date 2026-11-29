"""
Modelos/ esquema de la base de datos VITA MANAGER (PostgreSQL).
Esquema: vita_manager_bd. Todas las tablas usan claves primarias descriptivas.

Estas definiciones sirven como documentación del schema y para type hints.
El proyecto usa acceso directo a BD (psycopg2), no un ORM.
"""
from typing import Optional, TypedDict
from datetime import date, datetime


class Usuario(TypedDict, total=False):
    """Tabla: usuario. PK: id_usuario."""
    id_usuario: int
    username: str
    password: str
    rol: str
    nombres: str
    apellidos: str


class Cliente(TypedDict, total=False):
    """Tabla: cliente. PK: id_cliente."""
    id_cliente: int
    cedula: str
    nombres: str
    apellidos: str
    telefono: Optional[str]
    direccion: Optional[str]


class Producto(TypedDict, total=False):
    """Tabla: producto. PK: id_producto."""
    id_producto: int
    marca: str
    precio: float
    stock: int


class Factura(TypedDict, total=False):
    """Tabla: factura. PK: id_factura. FKs: id_cliente, id_usuario (vendedor)."""
    id_factura: int
    codigo: str
    id_cliente: int
    fecha: Optional[datetime]
    total: float
    estado: str
    metodo_pago: Optional[str]
    observaciones: Optional[str]
    id_usuario: Optional[int]  # vendedor
    comprobante_ruta: Optional[str]


class Venta(TypedDict, total=False):
    """Tabla: venta. PK: id_venta."""
    id_venta: int
    id_factura: int
    id_producto: int
    cantidad: int
    fecha: Optional[datetime]
    total: float


class Abono(TypedDict, total=False):
    """Tabla: abono. PK: id_abono. FKs: id_cliente, id_usuario (vendedor)."""
    id_abono: int
    codigo: str
    id_cliente: int
    monto: float
    fecha: Optional[datetime]
    id_usuario: Optional[int]  # vendedor


class Inventario(TypedDict, total=False):
    """Tabla: inventario. PK: id_inventario."""
    id_inventario: int
    id_producto: int
    id_usuario: int
    fecha_ingreso: datetime
    cantidad: int
    proveedor: Optional[str]
    ubicacion: Optional[str]
    costo_unitario: float
    tipo_movimiento: str


class Caja(TypedDict, total=False):
    """Tabla: caja. PK: id_caja. FK: id_usuario."""
    id_caja: int
    fecha: date
    id_usuario: Optional[int]
    caja_inicial: float
    total_ingresos: float
    total_egresos: float
    caja_final: Optional[float]
    estado: str
    fecha_cierre: Optional[datetime]


class MovimientoCaja(TypedDict, total=False):
    """Tabla: movimiento_caja. PK: id_movimiento."""
    id_movimiento: int
    id_caja: int
    id_usuario: Optional[int]
    tipo_movimiento: str
    monto: float
    descripcion: Optional[str]
    fecha: Optional[datetime]


class Auditoria(TypedDict, total=False):
    """Tabla: auditoria. PK: id_auditoria."""
    id_auditoria: int
    id_usuario: int
    fecha: datetime
    detalle: str
    modulo: str


# Resumen de PKs por tabla (para referencia)
PRIMARY_KEYS = {
    "usuario": "id_usuario",
    "cliente": "id_cliente",
    "producto": "id_producto",
    "factura": "id_factura",
    "venta": "id_venta",
    "abono": "id_abono",
    "inventario": "id_inventario",
    "caja": "id_caja",
    "movimiento_caja": "id_movimiento",
    "auditoria": "id_auditoria",
}
