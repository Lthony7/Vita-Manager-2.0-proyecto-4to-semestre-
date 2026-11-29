from Conexion.conexion_bd import ConexionDB
from Modulo.Eventos import registrar_evento
from Util.schema_bd import col_cliente_factura, col_factura_venta, col_producto_venta


class Ventas:
    def obtener_cliente_por_codigo(self, codigo):
        """Busca cliente por id_cliente o por cédula descriptiva."""
        if not codigo or not str(codigo).strip():
            return None
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return None
        try:
            cursor = conexion.cursor()
            codigo = str(codigo).strip()
            # Corrección: Uso de id_cliente según esquema descriptivo
            for sql_id, sql_cedula in [
                ("SELECT id_cliente, cedula, nombres, apellidos, COALESCE(telefono,''), COALESCE(direccion,'') FROM vita_manager_bd.cliente WHERE id_cliente = %s",
                 "SELECT id_cliente, cedula, nombres, apellidos, COALESCE(telefono,''), COALESCE(direccion,'') FROM vita_manager_bd.cliente WHERE cedula ILIKE %s"),
            ]:
                try:
                    if codigo.isdigit():
                        cursor.execute(sql_id, (int(codigo),))
                        row = cursor.fetchone()
                        if row:
                            return row
                    cursor.execute(sql_cedula, (codigo,))
                    return cursor.fetchone()
                except Exception:
                    continue
            return None
        finally:
            cursor.close()
            conexion.close()

    def stock_disponible(self, id_producto):
        """Devuelve el stock usando id_producto descriptivo."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return 0
        try:
            cursor = conexion.cursor()
            cursor.execute("SELECT stock FROM vita_manager_bd.producto WHERE id_producto = %s", (id_producto,))
            row = cursor.fetchone()
            return row[0] if row else 0
        finally:
            cursor.close()
            conexion.close()

    def registrar(self, id_factura, id_producto, cantidad, id_usuario=None):
        """Registra una línea de venta. id_factura e id_producto son descriptivos."""
        cantidad = int(cantidad)
        if cantidad < 1 or not id_factura:
            return None
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return None
        try:
            cursor = conexion.cursor()
            cursor.execute(
                "SELECT precio, stock FROM vita_manager_bd.producto WHERE id_producto = %s", (id_producto,)
            )
            row = cursor.fetchone()
            if not row:
                return None
            precio, stock = row[0], row[1]
            if stock < cantidad:
                return None
            total = round(precio * cantidad, 2)
            # Corrección: venta.id_factura y venta.id_producto
            cursor.execute(
                """INSERT INTO vita_manager_bd.venta (id_factura, id_producto, cantidad, total)
                   VALUES (%s, %s, %s, %s)""",
                (id_factura, id_producto, cantidad, total),
            )
            cursor.execute(
                "UPDATE vita_manager_bd.producto SET stock = stock - %s WHERE id_producto = %s",
                (cantidad, id_producto),
            )
            conexion.commit()
            registrar_evento(id_usuario, "Registrar venta", "Ventas")
            return total
        except Exception:
            conexion.rollback()
            return None
        finally:
            cursor.close()
            conexion.close()

    def listar(self):
        """Lista ventas uniendo tablas con columnas descriptivas."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return []
        try:
            cursor = conexion.cursor()
            col = col_cliente_factura(cursor)
            # Corrección: f.id_factura, v.id_venta, p.id_producto
            sql = f"""SELECT v.id_venta, c.nombres || ' ' || COALESCE(c.apellidos,'') AS cliente, p.marca, v.cantidad, v.total
                     FROM vita_manager_bd.venta v
                     JOIN vita_manager_bd.factura f ON v.id_factura = f.id_factura
                     JOIN vita_manager_bd.cliente c ON f.{col} = c.id_cliente
                     JOIN vita_manager_bd.producto p ON v.id_producto = p.id_producto
                     ORDER BY v.id_venta DESC"""
            cursor.execute(sql)
            return cursor.fetchall()
        finally:
            cursor.close()
            conexion.close()

    def listar_por_factura(self, id_factura):
        """Lista líneas de venta por id_factura. Usa columnas dinámicas (id_factura/factura_id, id_producto/producto_id)."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return []
        try:
            cursor = conexion.cursor()
            c_fact = col_factura_venta(cursor)
            c_prod = col_producto_venta(cursor)
            cursor.execute(
                f"""SELECT v.id_venta, v.{c_prod}, p.marca, v.cantidad, v.total
                   FROM vita_manager_bd.venta v
                   JOIN vita_manager_bd.producto p ON v.{c_prod} = p.id_producto
                   WHERE v.{c_fact} = %s
                   ORDER BY v.id_venta""",
                (id_factura,),
            )
            return cursor.fetchall()
        finally:
            cursor.close()
            conexion.close()

    def devolver_stock_por_factura(self, id_factura, id_usuario=None):
        """Devuelve stock al anular, usando id_factura e id_producto descriptivos."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return
        try:
            cursor = conexion.cursor()
            cursor.execute(
                "SELECT id_producto, cantidad FROM vita_manager_bd.venta WHERE id_factura = %s",
                (id_factura,),
            )
            filas = cursor.fetchall()
            for id_producto, cantidad in filas:
                cursor.execute(
                    "UPDATE vita_manager_bd.producto SET stock = stock + %s WHERE id_producto = %s",
                    (cantidad, id_producto),
                )
            conexion.commit()
            registrar_evento(id_usuario, "Devolver stock por factura", "Ventas")
        except Exception:
            conexion.rollback()
        finally:
            cursor.close()
            conexion.close()

    def modificar_factura(self, id_factura, id_cliente, lineas, id_usuario=None):
        """Modifica líneas de factura bajo el nuevo esquema descriptivo."""
        from Modulo.Facturas import Facturas
        f_mod = Facturas()
        factura_data = f_mod.obtener_por_id(id_factura)
        estado = str(factura_data[5] or "").lower() if factura_data and len(factura_data) > 5 else ""

        if not factura_data or estado not in ("pendiente", "pendiente_pago"):
            return None
        if not lineas:
            return None

        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return None
        try:
            cursor = conexion.cursor()
            # Devolver stock antes de borrar ventas antiguas
            cursor.execute("SELECT id_producto, cantidad FROM vita_manager_bd.venta WHERE id_factura = %s",
                           (id_factura,))
            filas_venta = cursor.fetchall()
            for p_id, cant in filas_venta:
                cursor.execute("UPDATE vita_manager_bd.producto SET stock = stock + %s WHERE id_producto = %s",
                               (cant, p_id))

            cursor.execute("DELETE FROM vita_manager_bd.venta WHERE id_factura = %s", (id_factura,))

            nuevo_total = 0
            for id_producto, cantidad in lineas:
                if cantidad < 1: continue
                cursor.execute("SELECT precio, stock FROM vita_manager_bd.producto WHERE id_producto = %s",
                               (id_producto,))
                row = cursor.fetchone()
                if not row or row[1] < cantidad:
                    conexion.rollback()
                    return None
                subtotal = round(row[0] * cantidad, 2)
                cursor.execute(
                    "INSERT INTO vita_manager_bd.venta (id_factura, id_producto, cantidad, total) VALUES (%s,%s,%s,%s)",
                    (id_factura, id_producto, cantidad, subtotal))
                cursor.execute("UPDATE vita_manager_bd.producto SET stock = stock - %s WHERE id_producto = %s",
                               (cantidad, id_producto))
                nuevo_total += subtotal

            cursor.execute("UPDATE vita_manager_bd.factura SET total = %s WHERE id_factura = %s",
                           (nuevo_total, id_factura))
            conexion.commit()
            registrar_evento(id_usuario, "Modificar factura (líneas)", "Ventas")
            return nuevo_total
        except Exception:
            conexion.rollback()
            return None
        finally:
            cursor.close()
            conexion.close()

    def devolucion_parcial(self, id_factura, lineas_devolucion, id_usuario=None):
        """Aplica devolución parcial sobre id_venta e id_factura descriptivos."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False
        try:
            cursor = conexion.cursor()
            for id_venta, cantidad_devolver in lineas_devolucion:
                if cantidad_devolver < 1: continue
                cursor.execute(
                    "SELECT id_producto, cantidad, total FROM vita_manager_bd.venta WHERE id_venta = %s AND id_factura = %s",
                    (id_venta, id_factura),
                )
                row = cursor.fetchone()
                if not row: continue
                id_prod, cant, tot = row[0], row[1], float(row[2])
                cant_dev = min(cantidad_devolver, cant)
                nueva_cant = cant - cant_dev

                if nueva_cant == 0:
                    cursor.execute("DELETE FROM vita_manager_bd.venta WHERE id_venta = %s", (id_venta,))
                else:
                    nuevo_tot = round((tot / cant) * nueva_cant, 2)
                    cursor.execute("UPDATE vita_manager_bd.venta SET cantidad = %s, total = %s WHERE id_venta = %s",
                                   (nueva_cant, nuevo_tot, id_venta))

                cursor.execute("UPDATE vita_manager_bd.producto SET stock = stock + %s WHERE id_producto = %s",
                               (cant_dev, id_prod))

            cursor.execute(
                "UPDATE vita_manager_bd.factura SET total = (SELECT SUM(total) FROM vita_manager_bd.venta WHERE id_factura = %s) WHERE id_factura = %s",
                (id_factura, id_factura))
            conexion.commit()
            registrar_evento(id_usuario, "Devolución parcial", "Ventas")
            return True
        except Exception:
            conexion.rollback()
            return False
        finally:
            cursor.close()
            conexion.close()

    def registrar_pedido_completo(self, id_cliente, lineas, vendedor_id=None):
        """Crea factura y registra ventas bajo el esquema: venta.id_factura = factura.id_factura."""
        if not lineas: return None
        from Modulo.Caja import puede_operar_caja
        ok_caja, msg = puede_operar_caja()
        if not ok_caja: return None, "caja", msg

        total_pedido = sum(l[4] for l in lineas)
        from Modulo.Facturas import Facturas
        modelo_factura = Facturas()
        resultado = modelo_factura.crear(id_cliente, total_pedido, vendedor_id or 1)
        if not resultado: return None, "Facturas.crear falló"

        id_factura, codigo = resultado
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return None, None, "Error de conexión"
        cursor = None
        try:
            cursor = conexion.cursor()
            col_fact = col_factura_venta(cursor)
            col_prod = col_producto_venta(cursor)
            for id_prod, marca, cant, precio, subt in lineas:
                cursor.execute("SELECT stock FROM vita_manager_bd.producto WHERE id_producto = %s", (id_prod,))
                r = cursor.fetchone()
                if not r or r[0] < cant:
                    conexion.rollback()
                    cursor.execute("DELETE FROM vita_manager_bd.factura WHERE id_factura = %s", (id_factura,))
                    conexion.commit()
                    return None, None, f"Stock insuficiente para {marca}"

                cursor.execute(
                    f"INSERT INTO vita_manager_bd.venta ({col_fact}, {col_prod}, cantidad, total) VALUES (%s,%s,%s,%s)",
                    (id_factura, id_prod, cant, subt))
                cursor.execute("UPDATE vita_manager_bd.producto SET stock = stock - %s WHERE id_producto = %s",
                               (cant, id_prod))

            conexion.commit()
            try:
                registrar_evento(vendedor_id, "Registrar pedido completo", "Ventas")
            except Exception:
                pass
            return (id_factura, codigo, total_pedido)
        except Exception as e:
            conexion.rollback()
            return None, None, str(e)
        finally:
            if cursor:
                cursor.close()
            if conexion:
                conexion.close()