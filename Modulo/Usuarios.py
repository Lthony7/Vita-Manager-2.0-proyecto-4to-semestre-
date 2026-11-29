from Conexion.conexion_bd import ConexionDB
from Modulo.Eventos import registrar_evento


class Usuarios:
    def __init__(self, rol_actual="invitado"):
        # 🔐 Siempre normalizado y sin espacios
        self.rol_actual = (rol_actual or "invitado").lower().strip()

    # ───────────────────────────────
    # Validaciones de rol por prefijo
    def _es_admin(self):
        return self.rol_actual.startswith("administrador")

    def _es_vendedor(self):
        return self.rol_actual.startswith("vendedor")

    def _es_bodega(self):
        return self.rol_actual.startswith("bodega")

    # ───────────────────────────────
    def listar(self):
        """Lista usuarios usando la estructura exacta: id_usuario, username, rol, nombres, apellidos."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return []

        try:
            cursor = conexion.cursor()
            cursor.execute("""
                SELECT id_usuario, username, rol, nombres, apellidos
                FROM vita_manager_bd.usuario
                ORDER BY id_usuario ASC
            """)
            return cursor.fetchall()
        finally:
            cursor.close()
            conexion.close()

    # ───────────────────────────────
    def nuevo_usuario(self, username, password, rol, nombres, apellidos, id_usuario_logueado=None):
        """id_usuario_logueado es quien hace la acción para el historial de eventos."""
        if not self._es_admin():
            print("Acceso denegado: solo administrador")
            return False

        if not all([username, password, rol, nombres, apellidos]):
            print("Todos los campos son obligatorios")
            return False

        # Validaciones de seguridad (Lógica de tus imágenes: username letras, password números)
        if len(username) > 10 or not username.isalpha():
            print("Usuario inválido: máximo 10 letras")
            return False
        if len(password) > 10 or not password.isdigit():
            print("Contraseña inválida: máximo 10 números")
            return False

        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False

        try:
            cursor = conexion.cursor()
            sql = """
                INSERT INTO vita_manager_bd.usuario (username, password, rol, nombres, apellidos)
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(sql, (
                username.strip(),
                password.strip(),
                rol.strip().lower(),
                nombres.strip(),
                apellidos.strip()
            ))
            conexion.commit()

            # Registrar en eventos si se proporciona el ID del que está operando
            if id_usuario_logueado:
                registrar_evento(id_usuario_logueado, "Crear usuario", "Usuarios")
            return True
        except Exception as e:
            print("Error al crear usuario:", e)
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()

    # ───────────────────────────────
    def actualizar(self, id_usuario_a_modificar, username, rol, id_usuario_logueado=None):
        if not self._es_admin():
            print("Acceso denegado: solo administrador")
            return False

        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False

        try:
            cursor = conexion.cursor()
            cursor.execute("""
                UPDATE vita_manager_bd.usuario
                SET username=%s, rol=%s
                WHERE id_usuario=%s
            """, (username.strip(), rol.strip().lower(), id_usuario_a_modificar))
            conexion.commit()

            if id_usuario_logueado:
                registrar_evento(id_usuario_logueado, "Actualizar usuario", "Usuarios")
            return True
        except Exception as e:
            print("Error al actualizar:", e)
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()

    # ───────────────────────────────
    def eliminar(self, id_usuario_a_borrar, id_usuario_logueado=None):
        if not self._es_admin():
            print("Acceso denegado: solo administrador")
            return False

        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False

        try:
            cursor = conexion.cursor()
            cursor.execute("DELETE FROM vita_manager_bd.usuario WHERE id_usuario=%s", (id_usuario_a_borrar,))
            conexion.commit()

            if id_usuario_logueado:
                registrar_evento(id_usuario_logueado, "Eliminar usuario", "Usuarios")
            return True
        except Exception as e:
            print("Error al eliminar:", e)
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()

    # ───────────────────────────────
    def cambiar_password(self, id_usuario, password_actual, password_nueva):
        if not password_nueva or len(password_nueva.strip()) < 4:
            return False, "La nueva contraseña debe tener al menos 4 caracteres."

        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False, "No hay conexión a la base de datos."
        try:
            cursor = conexion.cursor()
            cursor.execute("SELECT password FROM vita_manager_bd.usuario WHERE id_usuario = %s", (id_usuario,))
            row = cursor.fetchone()
            if not row:
                return False, "Usuario no encontrado."
            if row[0] != password_actual:
                return False, "La contraseña actual no es correcta."

            cursor.execute("UPDATE vita_manager_bd.usuario SET password = %s WHERE id_usuario = %s",
                           (password_nueva.strip(), id_usuario))
            conexion.commit()
            registrar_evento(id_usuario, "Cambiar contraseña", "Usuarios")
            return True, None
        except Exception as e:
            conexion.rollback()
            return False, str(e)
        finally:
            cursor.close()
            conexion.close()

    # ───────────────────────────────
    def buscar(self, filtro):
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return []

        try:
            cursor = conexion.cursor()
            like = f"%{filtro}%"
            cursor.execute("""
                SELECT id_usuario, username, rol, nombres, apellidos
                FROM vita_manager_bd.usuario
                WHERE username ILIKE %s
                   OR rol ILIKE %s
                   OR nombres ILIKE %s
                   OR apellidos ILIKE %s
                ORDER BY id_usuario
            """, (like, like, like, like))
            return cursor.fetchall()
        finally:
            cursor.close()
            conexion.close()