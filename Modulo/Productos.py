from Conexion.conexion_bd import ConexionDB
from Modulo.Eventos import registrar_evento


class Productos:
    def listar(self):
        """Lista todos los productos del esquema vita_manager_bd."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return []
        try:
            cursor = conexion.cursor()
            # Siguiendo la nomenclatura descriptiva: id_producto, marca, stock, precio
            sql = "SELECT id_producto, marca, stock, precio FROM vita_manager_bd.producto ORDER BY id_producto ASC"
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conexion.close()

    def obtener_por_id(self, id_producto):
        """Devuelve (id_producto, marca, stock, precio, fecha_ingreso, proveedor, unidad_medida) o None."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return None
        try:
            cursor = conexion.cursor()
            try:
                cursor.execute(
                    """SELECT id_producto, marca, stock, precio, fecha_ingreso, proveedor, unidad_medida
                       FROM vita_manager_bd.producto WHERE id_producto = %s""",
                    (id_producto,),
                )
                r = cursor.fetchone()
                if r:
                    return r
            except Exception:
                pass
            cursor.execute(
                "SELECT id_producto, marca, stock, precio FROM vita_manager_bd.producto WHERE id_producto = %s",
                (id_producto,),
            )
            r = cursor.fetchone()
            return (r + (None, None, "Unidad")) if r and len(r) == 4 else r
        except Exception:
            return None
        finally:
            cursor.close()
            conexion.close()

    def guardar(self, marca, stock, precio, proveedor=None, unidad_medida=None, usuario_id_operador=None):
        """Registra un nuevo producto. Valida tipos de datos y registra el evento."""
        try:
            stock_val = int(stock)
            precio_val = float(precio)
        except (TypeError, ValueError):
            print("Error: Stock debe ser entero y precio numérico.")
            return False

        if stock_val < 0 or precio_val < 0:
            return False

        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False
        try:
            cursor = conexion.cursor()
            prov = (proveedor or "").strip() or None
            um = (unidad_medida or "Unidad").strip() or "Unidad"
            try:
                cursor.execute(
                    """INSERT INTO vita_manager_bd.producto (marca, precio, stock, proveedor, unidad_medida)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (marca.strip(), precio_val, stock_val, prov, um),
                )
            except Exception:
                cursor.execute(
                    "INSERT INTO vita_manager_bd.producto (marca, precio, stock) VALUES (%s, %s, %s)",
                    (marca.strip(), precio_val, stock_val),
                )
            conexion.commit()

            if usuario_id_operador:
                registrar_evento(usuario_id_operador, f"Crear producto: {marca}", "Productos")
            return True
        except Exception as e:
            print(f"Error al guardar producto: {e}")
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()

    def actualizar(self, id_producto, marca, stock, precio, proveedor=None, unidad_medida=None, usuario_id_operador=None):
        """Actualiza los datos de un producto existente."""
        try:
            stock_val = int(stock)
            precio_val = float(precio)
        except (TypeError, ValueError):
            return False

        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False
        try:
            cursor = conexion.cursor()
            prov = (proveedor or "").strip() or None
            um = (unidad_medida or "Unidad").strip() or "Unidad"
            try:
                cursor.execute(
                    """UPDATE vita_manager_bd.producto SET marca=%s, precio=%s, stock=%s, proveedor=%s, unidad_medida=%s
                       WHERE id_producto=%s""",
                    (marca.strip(), precio_val, stock_val, prov, um, id_producto),
                )
            except Exception:
                cursor.execute(
                    "UPDATE vita_manager_bd.producto SET marca=%s, precio=%s, stock=%s WHERE id_producto=%s",
                    (marca.strip(), precio_val, stock_val, id_producto),
                )
            conexion.commit()

            if usuario_id_operador:
                registrar_evento(usuario_id_operador, f"Actualizar producto ID {id_producto}", "Productos")
            return True
        except Exception as e:
            print(f"Error al actualizar producto: {e}")
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()

    def eliminar(self, id_producto, usuario_id_operador=None):
        """Elimina un producto por su ID descriptivo."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False
        try:
            cursor = conexion.cursor()
            cursor.execute("DELETE FROM vita_manager_bd.producto WHERE id_producto=%s", (id_producto,))
            conexion.commit()

            if usuario_id_operador:
                registrar_evento(usuario_id_operador, f"Eliminar producto ID {id_producto}", "Productos")
            return True
        except Exception as e:
            print(f"Error al eliminar producto: {e}")
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()

    def registrar_ingreso(self, id_producto, cantidad, usuario_id_operador=None):
        """Suma cantidad al stock actual (útil para reposición de inventario)."""
        try:
            cantidad_val = int(cantidad)
            if cantidad_val < 1: return False
        except:
            return False

        conexion = ConexionDB.obtener_conexion()
        if conexion is None: return False
        try:
            cursor = conexion.cursor()
            cursor.execute(
                "UPDATE vita_manager_bd.producto SET stock = stock + %s WHERE id_producto = %s",
                (cantidad_val, id_producto)
            )
            conexion.commit()

            if usuario_id_operador:
                registrar_evento(usuario_id_operador, f"Ingreso stock ({cantidad_val}) producto ID {id_producto}",
                                 "Productos")
            return True
        except Exception as e:
            print(f"Error en ingreso de stock: {e}")
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()