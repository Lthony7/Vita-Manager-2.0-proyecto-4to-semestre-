from datetime import datetime
from Conexion.conexion_bd import ConexionDB
from Modulo.Eventos import registrar_evento
from Modulo.Caja import Caja, puede_operar_caja
from Modulo.Facturas import Facturas


class Abonos:
    def _abono_tiene_id_factura(self, cursor):
        """Detecta si la tabla abono tiene columna id_factura."""
        cursor.execute(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_schema='vita_manager_bd' AND table_name='abono' AND column_name='id_factura'"
        )
        return cursor.fetchone() is not None

    def saldo_pendiente(self, id_factura):
        """
        Devuelve el saldo pendiente de una factura: total - suma(abonos).
        Si abono no tiene id_factura, devuelve el total de la factura (sin abonos).
        """
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return None
        try:
            cursor = conexion.cursor()
            cursor.execute("SELECT total FROM vita_manager_bd.factura WHERE id_factura = %s", (id_factura,))
            row = cursor.fetchone()
            if not row:
                return None
            total = float(row[0] or 0)
            if not self._abono_tiene_id_factura(cursor):
                return total
            cursor.execute(
                "SELECT COALESCE(SUM(monto), 0) FROM vita_manager_bd.abono WHERE id_factura = %s",
                (id_factura,),
            )
            abonado = float(cursor.fetchone()[0] or 0)
            return round(total - abonado, 2)
        finally:
            cursor.close()
            conexion.close()

    def listar_por_factura(self, id_factura):
        """Lista los abonos aplicados a una factura. [(id_abono, codigo, monto, fecha), ...]"""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return []
        try:
            cursor = conexion.cursor()
            if not self._abono_tiene_id_factura(cursor):
                return []
            cursor.execute(
                """SELECT id_abono, codigo, monto, fecha
                   FROM vita_manager_bd.abono WHERE id_factura = %s ORDER BY fecha ASC""",
                (id_factura,),
            )
            return cursor.fetchall()
        finally:
            cursor.close()
            conexion.close()

    def obtener_por_id(self, abono_id):
        """Obtiene un abono por ID con datos del cliente y factura."""
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return None
        try:
            cursor = conexion.cursor()
            tiene_fact = self._abono_tiene_id_factura(cursor)
            if tiene_fact:
                cursor.execute(
                    """SELECT a.id_abono, a.codigo, a.monto, a.fecha,
                              TRIM(c.nombres || ' ' || COALESCE(c.apellidos, '')) AS cliente_nombre,
                              c.cedula, a.id_factura, f.codigo AS factura_codigo
                       FROM vita_manager_bd.abono a
                       JOIN vita_manager_bd.cliente c ON a.id_cliente = c.id_cliente
                       LEFT JOIN vita_manager_bd.factura f ON a.id_factura = f.id_factura
                       WHERE a.id_abono = %s""",
                    (abono_id,),
                )
            else:
                cursor.execute(
                    """SELECT a.id_abono, a.codigo, a.monto, a.fecha,
                              TRIM(c.nombres || ' ' || COALESCE(c.apellidos, '')) AS cliente_nombre,
                              c.cedula
                       FROM vita_manager_bd.abono a
                       JOIN vita_manager_bd.cliente c ON a.id_cliente = c.id_cliente
                       WHERE a.id_abono = %s""",
                    (abono_id,),
                )
            row = cursor.fetchone()
            if not row:
                return None
            d = {
                "id": row[0],
                "codigo": row[1],
                "monto": float(row[2] or 0),
                "fecha": row[3],
                "cliente_nombre": row[4],
                "cedula": row[5],
            }
            if tiene_fact and len(row) > 7:
                d["id_factura"] = row[6]
                d["factura_codigo"] = row[7]
            return d
        finally:
            cursor.close()
            conexion.close()

    def _generar_codigo(self):
        """Genera código único: ABN-AAAA-NNNN (ej. ABN-2026-0001)."""
        anio = datetime.now().year
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return f"ABN-{anio}-0001"
        try:
            cursor = conexion.cursor()
            cursor.execute(
                """SELECT COALESCE(MAX(CAST(SUBSTRING(codigo FROM 10) AS INTEGER)), 0) + 1
                   FROM vita_manager_bd.abono WHERE codigo LIKE %s""",
                (f"ABN-{anio}-%",),
            )
            num = cursor.fetchone()[0]
            return f"ABN-{anio}-{num:04d}"
        except Exception:
            return f"ABN-{anio}-0001"
        finally:
            cursor.close()
            conexion.close()

    def registrar_abono_a_factura(self, id_factura, monto, id_usuario_operador=None):
        """
        Registra un abono aplicado a una factura. Reduce el saldo pendiente.
        Si el abono cubre el saldo total, marca la factura como pagada.
        Ej: factura $250, abono $200 -> saldo queda $50.
        """
        monto_f = float(monto)
        if monto_f <= 0:
            return None, "Monto inválido."

        # Obtener datos de la factura
        fact_mod = Facturas()
        factura = fact_mod.obtener_por_id(id_factura)
        if not factura:
            return None, "Factura no encontrada."
        estado = str(factura[5] or "").lower()
        if estado == "pagada":
            return None, "La factura ya está pagada."
        if estado == "anulada":
            return None, "No se pueden registrar abonos a facturas anuladas."

        saldo = self.saldo_pendiente(id_factura)
        if saldo is None:
            return None, "Error al calcular el saldo."
        if monto_f > saldo:
            return None, f"Monto mayor al saldo pendiente (${saldo:.2f})."

        # Verificar caja abierta
        ok_caja, msg_caja = puede_operar_caja()
        if not ok_caja:
            return None, msg_caja

        caja_mod = Caja()
        abierta = caja_mod.caja_abierta_hoy()
        id_caja = abierta[0]
        id_cliente = factura[2]
        codigo_factura = factura[1]

        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return None, "Sin conexión."

        try:
            cursor = conexion.cursor()
            tiene_fact = self._abono_tiene_id_factura(cursor)

            codigo = self._generar_codigo()
            if tiene_fact:
                cursor.execute(
                    """INSERT INTO vita_manager_bd.abono (codigo, id_cliente, monto, id_usuario, id_factura)
                       VALUES (%s, %s, %s, %s, %s) RETURNING id_abono""",
                    (codigo, id_cliente, monto_f, id_usuario_operador or 1, id_factura),
                )
            else:
                return None, "Ejecute la migración: sql/migracion_abono_a_factura.sql para vincular abonos a facturas."
            abono_id = cursor.fetchone()[0]

            nuevo_saldo = round(saldo - monto_f, 2)
            if nuevo_saldo <= 0 and tiene_fact:
                cursor.execute(
                    "UPDATE vita_manager_bd.factura SET estado = 'pagada', metodo_pago = 'Abonos' WHERE id_factura = %s",
                    (id_factura,),
                )

            conexion.commit()
            registrar_evento(id_usuario_operador, f"Abono {codigo} a factura {codigo_factura}", "Abonos")

            concepto = f"Abono factura {codigo_factura}"
            caja_mod.registrar_movimiento(id_caja, "INGRESO", concepto, monto_f, id_usuario_operador)

            return (abono_id, codigo, nuevo_saldo)
        except Exception as e:
            conexion.rollback()
            return None, str(e)
        finally:
            cursor.close()
            conexion.close()

    def registrar_abono(self, id_cliente, monto, id_usuario_operador=None, factura_codigo=None):
        """
        Registra un abono (sin factura). Mantiene compatibilidad.
        Para abonos aplicados a factura use registrar_abono_a_factura(id_factura, monto).
        """
        if not monto or float(monto) <= 0:
            return None, "Monto inválido."
        ok_caja, msg_caja = puede_operar_caja()
        if not ok_caja:
            return None, msg_caja
        caja_mod = Caja()
        abierta = caja_mod.caja_abierta_hoy()
        id_caja = abierta[0]
        codigo = self._generar_codigo()
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return None, "Sin conexión."
        try:
            cursor = conexion.cursor()
            cursor.execute(
                """INSERT INTO vita_manager_bd.abono (codigo, id_cliente, monto, id_usuario)
                   VALUES (%s, %s, %s, %s) RETURNING id_abono""",
                (codigo, id_cliente, float(monto), id_usuario_operador or 1),
            )
            abono_id = cursor.fetchone()[0]
            conexion.commit()
            registrar_evento(id_usuario_operador, f"Registrar abono {codigo}", "Abonos")
            concepto = f"Abono factura {factura_codigo}" if factura_codigo else f"Abono cliente ID {id_cliente}"
            caja_mod.registrar_movimiento(id_caja, "INGRESO", concepto, monto, id_usuario_operador)
            return (abono_id, codigo)
        except Exception as e:
            conexion.rollback()
            return None, str(e)
        finally:
            cursor.close()
            conexion.close()


# --- Funciones de Utilidad ---

def generar_comprobante_abono(abono_id, ruta):
    """Genera un comprobante en PDF simple usando reportlab."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.units import cm
    except ImportError:
        return False

    datos = Abonos().obtener_por_id(abono_id)
    if not datos: return False

    try:
        doc = SimpleDocTemplate(ruta, pagesize=A4)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("T", parent=styles["Heading1"], alignment=1)

        f_txt = datos["fecha"].strftime("%d/%m/%Y %H:%M") if hasattr(datos["fecha"], "strftime") else str(
            datos["fecha"])

        story = [
            Paragraph("VITA MANAGER - COMPROBANTE DE ABONO", title_style),
            Spacer(1, 1 * cm),
            Paragraph(f"<b>Número de Abono:</b> {datos['codigo']}"),
            Paragraph(f"<b>Fecha:</b> {f_txt}"),
            Spacer(1, 0.5 * cm),
            Paragraph(f"<b>Cliente:</b> {datos['cliente_nombre']}"),
            Paragraph(f"<b>Cédula/RUC:</b> {datos['cedula']}"),
            Spacer(1, 0.5 * cm),
            Paragraph(f"<b>MONTO ABONADO:</b> ${datos['monto']:.2f}"),
            Spacer(1, 2 * cm),
            Paragraph("__________________________", ParagraphStyle("F", alignment=1)),
            Paragraph("Firma Autorizada", ParagraphStyle("F2", alignment=1))
        ]
        doc.build(story)
        return True
    except:
        return False