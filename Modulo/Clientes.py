from Conexion.conexion_bd import ConexionDB
from Modulo.Eventos import registrar_evento


class Clientes:
    def listar(self):
        """Devuelve todos los clientes ordenados por ID."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return []
        try:
            cursor = conexion.cursor()
            # Usando nombres descriptivos según tu esquema vita_manager_bd
            sql = """SELECT id_cliente, cedula, nombres, apellidos, 
                            COALESCE(telefono,'') as telefono, 
                            COALESCE(direccion,'') as direccion
                     FROM vita_manager_bd.cliente 
                     ORDER BY id_cliente ASC"""
            cursor.execute(sql)
            return cursor.fetchall()
        except Exception as e:
            print(f"Error al listar clientes: {e}")
            return []
        finally:
            cursor.close()
            conexion.close()

    def guardar(self, cedula, nombres, apellidos, telefono=None, direccion=None, id_usuario_operador=None):
        """Alias para nuevo_cliente."""
        return self.nuevo_cliente(cedula, nombres, apellidos, telefono, direccion, id_usuario_operador)

    def nuevo_cliente(self, cedula, nombres, apellidos, telefono=None, direccion=None, id_usuario_operador=None):
        """Inserta un cliente y registra el evento."""
        if not cedula or not nombres or not apellidos:
            print("Error: Cédula, nombres y apellidos son obligatorios.")
            return False

        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False
        try:
            cursor = conexion.cursor()
            sql = """INSERT INTO vita_manager_bd.cliente (cedula, nombres, apellidos, telefono, direccion) 
                     VALUES (%s, %s, %s, %s, %s)"""

            valores = (
                cedula.strip(),
                nombres.strip(),
                apellidos.strip(),
                (telefono or "").strip() or None,
                (direccion or "").strip() or None
            )

            cursor.execute(sql, valores)
            conexion.commit()

            if id_usuario_operador:
                registrar_evento(id_usuario_operador, f"Crear cliente: {nombres} {apellidos}", "Clientes")
            return True
        except Exception as e:
            print(f"Error al crear cliente: {e}")
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()

    def actualizar(self, id_cliente, cedula, nombres, apellidos, telefono=None, direccion=None,
                   id_usuario_operador=None):
        """Actualiza los datos de un cliente existente."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False
        try:
            cursor = conexion.cursor()
            sql = """UPDATE vita_manager_bd.cliente 
                     SET cedula=%s, nombres=%s, apellidos=%s, telefono=%s, direccion=%s 
                     WHERE id_cliente=%s"""

            valores = (
                cedula.strip(),
                nombres.strip(),
                apellidos.strip(),
                (telefono or "").strip() or None,
                (direccion or "").strip() or None,
                id_cliente
            )

            cursor.execute(sql, valores)
            conexion.commit()

            if id_usuario_operador:
                registrar_evento(id_usuario_operador, f"Actualizar cliente ID {id_cliente}", "Clientes")
            return True
        except Exception as e:
            print(f"Error al actualizar cliente: {e}")
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()

    def eliminar(self, id_cliente, id_usuario_operador=None):
        """Borra permanentemente un cliente."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False
        try:
            cursor = conexion.cursor()
            cursor.execute("DELETE FROM vita_manager_bd.cliente WHERE id_cliente = %s", (id_cliente,))
            conexion.commit()

            if id_usuario_operador:
                registrar_evento(id_usuario_operador, f"Eliminar cliente ID {id_cliente}", "Clientes")
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Error al eliminar cliente: {e}")
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()

    def buscar(self, filtro):
        """Búsqueda por ID (exacto) o cédula (contiene). Si el texto es un número sin ceros a la izquierda, busca solo por ID."""
        if not (filtro or "").strip():
            return self.listar()

        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return []
        try:
            cursor = conexion.cursor()
            val = filtro.strip()
            # Si es un número sin ceros a la izquierda (ej: 5, 15, 123), búsqueda exacta por ID
            try:
                id_val = int(val)
                if str(id_val) == val:
                    sql = """SELECT id_cliente, cedula, nombres, apellidos, COALESCE(telefono,''), COALESCE(direccion,'')
                             FROM vita_manager_bd.cliente 
                             WHERE id_cliente = %s
                             ORDER BY id_cliente"""
                    cursor.execute(sql, (id_val,))
                    return cursor.fetchall()
            except ValueError:
                pass

            # Búsqueda por cédula (contiene)
            patron = f"%{val}%"
            sql = """SELECT id_cliente, cedula, nombres, apellidos, COALESCE(telefono,''), COALESCE(direccion,'')
                     FROM vita_manager_bd.cliente 
                     WHERE cedula ILIKE %s
                     ORDER BY id_cliente"""
            cursor.execute(sql, (patron,))
            return cursor.fetchall()
        except Exception as e:
            print(f"Error en búsqueda: {e}")
            return []
        finally:
            cursor.close()
            conexion.close()

    def buscar_por_nombre(self, filtro):
        """Búsqueda específica para autocompletado o filtrado por nombre."""
        if not (filtro or "").strip():
            return []
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return []
        try:
            cursor = conexion.cursor()
            patron = f"%{filtro.strip()}%"
            sql = """SELECT id_cliente, cedula, nombres, apellidos, COALESCE(telefono,''), COALESCE(direccion,'')
                     FROM vita_manager_bd.cliente 
                     WHERE nombres ILIKE %s OR apellidos ILIKE %s 
                     ORDER BY id_cliente"""
            cursor.execute(sql, (patron, patron))
            return cursor.fetchall()
        finally:
            cursor.close()
            conexion.close()