import os
import psycopg2

class ConexionDB:
    @staticmethod
    def obtener_conexion():
        password = os.environ.get("TRACEFLOW_DB_PASSWORD")
        if not password:
            return None

        try:
            return psycopg2.connect(
                host="localhost",
                user="postgres",
                password=password,
                database="vita_manager",
                port="5432",
            )
        except Exception as e:
            print("Error de conexión:", e)
            return None
