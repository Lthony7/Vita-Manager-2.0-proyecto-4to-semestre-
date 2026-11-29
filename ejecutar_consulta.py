#!/usr/bin/env python
"""Ejecuta una consulta SELECT y devuelve resultados como JSON."""

import json
import sys

# Asegurar que el proyecto esté en el path
sys.path.insert(0, ".")

from Conexion.conexion_bd import ConexionDB


def ejecutar_select(sql, limit=200):
    """
    Ejecuta la consulta SELECT.
    - No modifica la BD.
    - Limita a `limit` filas si la consulta no tiene LIMIT.
    - Devuelve lista de objetos con claves = nombres de columna.
    """
    if "LIMIT" not in sql.upper() and "limit" not in sql.lower():
        sql = sql.rstrip()
        if sql.endswith(";"):
            sql = sql[:-1]
        sql = f"{sql} LIMIT {limit}"
    
    conn = ConexionDB.obtener_conexion()
    if conn is None:
        return {"error": "No se pudo conectar a la base de datos"}
    
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        columns = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        cursor.close()
        conn.close()
        
        resultado = []
        for row in rows:
            obj = {}
            for i, col in enumerate(columns):
                val = row[i]
                if hasattr(val, "isoformat"):
                    val = val.isoformat()
                elif val is not None and not isinstance(val, (str, int, float, bool)):
                    val = str(val)
                obj[col] = val
            resultado.append(obj)
        
        return resultado
    except Exception as e:
        if conn:
            conn.close()
        return {"error": str(e)}


if __name__ == "__main__":
    # Esquema real: tabla "cliente", columna "id_cliente"
    consulta = """SELECT id_cliente, cedula, nombres, apellidos
FROM vita_manager_bd.cliente
ORDER BY id_cliente ASC;"""
    
    resultado = ejecutar_select(consulta)
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
