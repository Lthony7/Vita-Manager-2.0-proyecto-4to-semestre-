"""
Detección de columnas en vita_manager_bd para compatibilidad con esquemas legacy.
Consulta information_schema para usar la columna existente en cada tabla.
"""


def col_cliente_factura(cursor):
    """Columna FK cliente en factura: id_cliente (descriptivo) o cliente_id (legacy)."""
    try:
        cursor.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'vita_manager_bd' AND table_name = 'factura'
            AND column_name IN ('id_cliente', 'cliente_id')
        """)
        cols = [r[0] for r in cursor.fetchall()]
        return "id_cliente" if "id_cliente" in cols else ("cliente_id" if "cliente_id" in cols else "id_cliente")
    except Exception:
        return "id_cliente"


def col_factura_venta(cursor):
    """Columna FK factura en venta: id_factura (descriptivo) o factura_id (legacy)."""
    try:
        cursor.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'vita_manager_bd' AND table_name = 'venta'
            AND column_name IN ('id_factura', 'factura_id')
        """)
        cols = [r[0] for r in cursor.fetchall()]
        return "id_factura" if "id_factura" in cols else ("factura_id" if "factura_id" in cols else "id_factura")
    except Exception:
        return "id_factura"


def col_producto_venta(cursor):
    """Columna FK producto en venta: id_producto (descriptivo) o producto_id (legacy)."""
    try:
        cursor.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'vita_manager_bd' AND table_name = 'venta'
            AND column_name IN ('id_producto', 'producto_id')
        """)
        cols = [r[0] for r in cursor.fetchall()]
        return "id_producto" if "id_producto" in cols else ("producto_id" if "producto_id" in cols else "id_producto")
    except Exception:
        return "id_producto"


def col_usuario_factura(cursor):
    """Columna FK usuario/vendedor en factura: id_usuario (descriptivo), vendedor_id o usuario_id (legacy)."""
    try:
        cursor.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'vita_manager_bd' AND table_name = 'factura'
            AND column_name IN ('id_usuario', 'vendedor_id', 'usuario_id')
        """)
        cols = [r[0] for r in cursor.fetchall()]
        if "id_usuario" in cols:
            return "id_usuario"
        if "vendedor_id" in cols:
            return "vendedor_id"
        if "usuario_id" in cols:
            return "usuario_id"
        return "id_usuario"
    except Exception:
        return "id_usuario"
