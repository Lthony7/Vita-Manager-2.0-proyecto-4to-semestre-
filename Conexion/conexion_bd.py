import psycopg2

class ConexionDB:
    @staticmethod
    def obtener_conexion():
        try:
            return psycopg2.connect(
                host='localhost',
                user='postgres',
                password='Antho2018',
                database='vita_manager',
                port='5432'
            )
        except Exception as e:
            print("Error de conexión:", e)
            return None