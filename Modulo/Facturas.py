from datetime import datetime, date
from Conexion.conexion_bd import ConexionDB
from Modulo.Eventos import registrar_evento
from Modulo.Caja import Caja
from Util.schema_bd import col_cliente_factura, col_usuario_factura


class Facturas:
    def _get_cols(self, cursor, tabla):
        """Detecta las columnas reales para evitar errores de nombres legacy."""
        cursor.execute(
            f"SELECT column_name FROM information_schema.columns WHERE table_schema = 'vita_manager_bd' AND table_name = '{tabla}'")
        return {r[0] for r in cursor.fetchall()}

    def _generar_codigo(self):
        """Genera código único: FAC-AAAA-NNNN (ej. FAC-2026-0001)."""
        anio = datetime.now().year
        conexion = ConexionDB.obtener_conexion()
        if conexion is None: return f"FAC-{anio}-0001"
        try:
            cursor = conexion.cursor()
            cursor.execute(
                """SELECT COALESCE(MAX(CAST(SUBSTRING(codigo FROM 10) AS INTEGER)), 0) + 1
                   FROM vita_manager_bd.factura WHERE codigo LIKE %s""",
                (f"FAC-{anio}-%",),
            )
            num = cursor.fetchone()[0]
            return f"FAC-{anio}-{num:04d}"
        except:
            return f"FAC-{anio}-0001"
        finally:
            cursor.close()
            conexion.close()

    def crear(self, id_cliente, total, id_usuario_vendedor):
        """Crea una factura con estado pendiente_pago. Usa id_cliente e id_usuario (lógica descriptiva)."""
        codigo = self._generar_codigo()
        conexion = ConexionDB.obtener_conexion()
        if not conexion: return None
        try:
            cursor = conexion.cursor()
            c_cli = col_cliente_factura(cursor)
            c_usr = col_usuario_factura(cursor)

            cursor.execute(
                f"""INSERT INTO vita_manager_bd.factura (codigo, {c_cli}, {c_usr}, fecha, total, estado)
                   VALUES (%s, %s, %s, CURRENT_TIMESTAMP, %s, 'pendiente_pago')
                   RETURNING id_factura""",
                (codigo, id_cliente, id_usuario_vendedor, total),
            )
            factura_id = cursor.fetchone()[0]
            conexion.commit()

            registrar_evento(id_usuario_vendedor, f"Generar factura {codigo}", "Facturas")
            return (factura_id, codigo)
        except Exception as e:
            print(f"Error al crear factura: {e}")
            conexion.rollback()
            return None
        finally:
            cursor.close()
            conexion.close()

    def marcar_pagada(self, id_factura, metodo_pago, comprobante_ruta=None, id_usuario_operador=None):
        """Registra el pago en caja y actualiza la factura a 'pagada'. Usa saldo pendiente si hay abonos."""
        factura = self.obtener_por_id(id_factura)
        if not factura: return False, "Factura no encontrada"

        codigo = factura[1]
        total = float(factura[4])
        from Modulo.Abonos import Abonos
        abonos_mod = Abonos()
        saldo = abonos_mod.saldo_pendiente(id_factura)
        monto_a_registrar = float(saldo) if saldo is not None and saldo > 0 else total

        # Operación con Caja
        caja_mod = Caja()
        abierta = caja_mod.caja_abierta_hoy()
        if not abierta:
            return False, "No hay una caja abierta para hoy."

        id_caja = abierta[0]
        ok_mov, res_mov = caja_mod.registrar_movimiento(id_caja, "INGRESO", f"Pago Factura {codigo}", monto_a_registrar,
                                                        id_usuario_operador)

        if not ok_mov:
            return False, f"Error en caja: {res_mov}"

        conexion = ConexionDB.obtener_conexion()
        try:
            cursor = conexion.cursor()
            cols = self._get_cols(cursor, 'factura')
            if comprobante_ruta and "comprobante_ruta" in cols:
                cursor.execute(
                    "UPDATE vita_manager_bd.factura SET estado = 'pagada', metodo_pago = %s, comprobante_ruta = %s WHERE id_factura = %s",
                    (metodo_pago, comprobante_ruta, id_factura)
                )
            else:
                cursor.execute(
                    "UPDATE vita_manager_bd.factura SET estado = 'pagada', metodo_pago = %s WHERE id_factura = %s",
                    (metodo_pago, id_factura)
                )
            conexion.commit()
            registrar_evento(id_usuario_operador, f"Pago recibido factura {codigo}", "Facturas")
            return True
        except Exception as e:
            conexion.rollback()
            return False, str(e)
        finally:
            conexion.close()

    def obtener_por_id(self, id_factura):
        """Retorna (id_factura, codigo, id_cliente, fecha, total, estado, metodo_pago, comprobante_ruta,
           observaciones, id_usuario, nombres, apellidos). Campos opcionales como None si no existen."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion: return None
        try:
            cursor = conexion.cursor()
            cols = self._get_cols(cursor, 'factura')
            c_cli = "id_cliente" if "id_cliente" in cols else "cliente_id"
            c_usr = col_usuario_factura(cursor)
            comp = f"f.comprobante_ruta" if "comprobante_ruta" in cols else "NULL::VARCHAR"
            obs = f"f.observaciones" if "observaciones" in cols else "NULL::TEXT"
            if c_usr in cols:
                sql = f"""SELECT f.id_factura, f.codigo, f.{c_cli}, f.fecha, f.total, f.estado, f.metodo_pago,
                                 {comp}, {obs}, f.{c_usr}, COALESCE(u.nombres,''), COALESCE(u.apellidos,'')
                          FROM vita_manager_bd.factura f
                          LEFT JOIN vita_manager_bd.usuario u ON f.{c_usr} = u.id_usuario
                          WHERE f.id_factura = %s"""
            else:
                sql = f"""SELECT f.id_factura, f.codigo, f.{c_cli}, f.fecha, f.total, f.estado, f.metodo_pago,
                                 {comp}, {obs}, NULL::INTEGER, ''::VARCHAR, ''::VARCHAR
                          FROM vita_manager_bd.factura f WHERE f.id_factura = %s"""
            cursor.execute(sql, (id_factura,))
            return cursor.fetchone()
        except Exception:
            cursor.execute(
                f"""SELECT id_factura, codigo, {c_cli}, fecha, total, estado, metodo_pago,
                           NULL, NULL, NULL, '', ''
                    FROM vita_manager_bd.factura WHERE id_factura = %s""", (id_factura,)
            )
            return cursor.fetchone()
        finally:
            conexion.close()

    def anular(self, id_factura, id_usuario_operador):
        """Cambia estado a 'anulada'. No devuelve dinero automáticamente (requiere nota de crédito manual)."""
        conexion = ConexionDB.obtener_conexion()
        try:
            cursor = conexion.cursor()
            cursor.execute("UPDATE vita_manager_bd.factura SET estado = 'anulada' WHERE id_factura = %s", (id_factura,))
            conexion.commit()
            registrar_evento(id_usuario_operador, f"Anular factura ID {id_factura}", "Facturas")
            return True
        except:
            conexion.rollback()
            return False
        finally:
            conexion.close()

    def actualizar_observaciones(self, id_factura, texto):
        """Actualiza el campo observaciones de la factura."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion: return False
        try:
            cursor = conexion.cursor()
            cols = self._get_cols(cursor, 'factura')
            if "observaciones" not in cols:
                return False
            cursor.execute("UPDATE vita_manager_bd.factura SET observaciones = %s WHERE id_factura = %s",
                          (texto or "", id_factura))
            conexion.commit()
            return cursor.rowcount > 0
        except Exception:
            conexion.rollback()
            return False
        finally:
            conexion.close()

    def guardar_comprobante(self, id_factura, ruta):
        """Guarda la ruta del comprobante/voucher en la factura."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion: return False
        try:
            cursor = conexion.cursor()
            cols = self._get_cols(cursor, 'factura')
            if "comprobante_ruta" not in cols:
                return False
            cursor.execute("UPDATE vita_manager_bd.factura SET comprobante_ruta = %s WHERE id_factura = %s",
                          (ruta, id_factura))
            conexion.commit()
            return cursor.rowcount > 0
        except Exception:
            conexion.rollback()
            return False
        finally:
            conexion.close()

    def agregar_observacion(self, id_factura, texto):
        """Añade texto a las observaciones existentes (concatena)."""
        factura = self.obtener_por_id(id_factura)
        if not factura or len(factura) < 9:
            return False
        actual = (factura[8] or "").strip()
        nuevo = f"{actual}\n{texto}".strip() if actual else texto
        return self.actualizar_observaciones(id_factura, nuevo)

    def listar(self, limite=50):
        """Lista facturas con JOIN a clientes usando nombres descriptivos."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion: return []
        try:
            cursor = conexion.cursor()
            cols_f = self._get_cols(cursor, 'factura')
            c_cli = "id_cliente" if "id_cliente" in cols_f else "cliente_id"

            sql = f"""SELECT f.id_factura, f.codigo, c.nombres || ' ' || COALESCE(c.apellidos,'') as cliente,
                             f.fecha, f.total, f.estado
                      FROM vita_manager_bd.factura f
                      JOIN vita_manager_bd.cliente c ON f.{c_cli} = c.id_cliente
                      ORDER BY f.id_factura DESC LIMIT %s"""
            cursor.execute(sql, (limite,))
            return cursor.fetchall()
        finally:
            conexion.close()