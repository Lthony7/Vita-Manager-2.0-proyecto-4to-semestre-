"""
Módulo de respaldo y restauración de la base de datos PostgreSQL.
Usa pg_dump para crear respaldo y psql para restaurar (formato SQL plano).
"""
import os
import subprocess
from datetime import datetime

from Conexion.conexion_bd import ConexionDB


def crear_respaldo(ruta):
    """
    Crea un respaldo completo de la base de datos en un archivo SQL.

    :param ruta: Ruta al archivo .sql donde guardar el respaldo, o directorio
                 (en ese caso se crea un archivo respaldo_traceflow_YYYYMMDD_HHMMSS.sql).
    :return: (True, ruta_archivo) si OK, (False, mensaje_error) si falla.
    """
    params = ConexionDB.obtener_parametros()
    if not ruta:
        return False, "Ruta no especificada."

    ruta = os.path.abspath(ruta)
    if os.path.isdir(ruta) or (not ruta.lower().endswith(".sql") and not os.path.splitext(ruta)[1]):
        nombre = f"respaldo_traceflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"
        ruta_archivo = os.path.join(ruta, nombre)
    else:
        ruta_archivo = ruta

    dir_out = os.path.dirname(ruta_archivo)
    if dir_out and not os.path.isdir(dir_out):
        try:
            os.makedirs(dir_out, exist_ok=True)
        except OSError as e:
            return False, f"No se pudo crear el directorio: {e}"

    env = os.environ.copy()
    env["PGPASSWORD"] = str(params.get("password", ""))

    schema = params.get("schema", "vita_manager_bd")
    cmd = [
        "pg_dump",
        "-h", str(params.get("host", "localhost")),
        "-p", str(params.get("port", "5432")),
        "-U", str(params.get("user", "postgres")),
        "-d", str(params.get("database", "vita_manager")),
        "-n", schema,
        "-F", "p",
        "--clean",
        "--if-exists",
        "-f", ruta_archivo,
    ]

    try:
        result = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode != 0:
            stderr = (result.stderr or "").strip()
            return False, stderr or f"pg_dump terminó con código {result.returncode}"
        return True, ruta_archivo
    except FileNotFoundError:
        return False, (
            "No se encontró 'pg_dump'. Asegúrese de que PostgreSQL esté instalado "
            "y que la carpeta bin (ej. C:\\Program Files\\PostgreSQL\\16\\bin) esté en el PATH."
        )
    except subprocess.TimeoutExpired:
        return False, "Tiempo de espera agotado al crear el respaldo."
    except Exception as e:
        return False, str(e)


def restaurar_respaldo(archivo):
    """
    Restaura la base de datos desde un archivo SQL generado por crear_respaldo.

    :param archivo: Ruta al archivo .sql del respaldo.
    :return: (True, None) si OK, (False, mensaje_error) si falla.
    """
    params = ConexionDB.obtener_parametros()
    if not archivo or not str(archivo).strip():
        return False, "Archivo no especificado."

    archivo = os.path.abspath(str(archivo).strip())
    if not os.path.isfile(archivo):
        return False, f"El archivo no existe: {archivo}"

    env = os.environ.copy()
    env["PGPASSWORD"] = str(params.get("password", ""))

    cmd = [
        "psql",
        "-h", str(params.get("host", "localhost")),
        "-p", str(params.get("port", "5432")),
        "-U", str(params.get("user", "postgres")),
        "-d", str(params.get("database", "vita_manager")),
        "-f", archivo,
        "-v", "ON_ERROR_STOP=1",
    ]

    try:
        result = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            timeout=600,
        )
        if result.returncode != 0:
            stderr = (result.stderr or "").strip()
            return False, stderr or f"psql terminó con código {result.returncode}"
        return True, None
    except FileNotFoundError:
        return False, (
            "No se encontró 'psql'. Asegúrese de que PostgreSQL esté instalado "
            "y que la carpeta bin esté en el PATH."
        )
    except subprocess.TimeoutExpired:
        return False, "Tiempo de espera agotado al restaurar."
    except Exception as e:
        return False, str(e)
