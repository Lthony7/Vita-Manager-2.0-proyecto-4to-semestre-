from Conexion.conexion_bd import ConexionDB


class Login:

    def __init__(self, usuario, password):
        self.usuario = usuario
        self.password = password

    def validar(self):
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return None

        try:
            cursor = conexion.cursor()
            sql = """
                SELECT id_usuario, rol, nombres, apellidos
                FROM vita_manager_bd.usuario
                WHERE username = %s AND password = %s
            """
            cursor.execute(sql, (self.usuario, self.password))
            resultado = cursor.fetchone()

            if resultado:
                return {
                    "id": resultado[0],
                    "rol": resultado[1].lower(),
                    "nombres": resultado[2],
                    "apellidos": resultado[3]
                }
            else:
                return None
        finally:
            cursor.close()
            conexion.close()
