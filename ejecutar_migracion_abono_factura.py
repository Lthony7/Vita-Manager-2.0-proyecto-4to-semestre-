"""Ejecuta la migración para vincular abonos a facturas (id_factura en tabla abono)."""
import sys
sys.path.insert(0, ".")

from Conexion.conexion_bd import ConexionDB

SQL = """
SET search_path TO vita_manager_bd;
ALTER TABLE abono ADD COLUMN IF NOT EXISTS id_factura INTEGER REFERENCES vita_manager_bd.factura(id_factura);
CREATE INDEX IF NOT EXISTS idx_abono_id_factura ON vita_manager_bd.abono(id_factura);
"""

def main():
    conn = ConexionDB.obtener_conexion()
    if not conn:
        print("Error: No se pudo conectar a la base de datos.")
        return 1
    try:
        conn.autocommit = True
        cur = conn.cursor()
        for stmt in SQL.strip().split(";"):
            stmt = stmt.strip()
            if stmt:
                cur.execute(stmt)
        cur.close()
        print("Migración ejecutada correctamente. Ya puede registrar abonos a facturas.")
        return 0
    except Exception as e:
        print(f"Error: {e}")
        return 1
    finally:
        conn.close()

if __name__ == "__main__":
    sys.exit(main())
