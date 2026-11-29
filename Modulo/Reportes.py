from datetime import date
from Conexion.conexion_bd import ConexionDB
from Util.config_app import get_umbral_stock_bajo
from Util.schema_bd import col_cliente_factura, col_usuario_factura, col_factura_venta, col_producto_venta


class Reportes:
    def estadisticas_dashboard(self):
        """Métricas clave para la pantalla de inicio con SQL directo y eficiente."""
        out = {
            "ventas_hoy": 0, "total_ventas_hoy": 0.0, "facturas_pendientes": 0,
            "total_clientes": 0, "total_productos": 0, "productos_stock_bajo": 0,
            "productos_agotados": [], "productos_proximos_agotarse": []
        }
        conexion = ConexionDB.obtener_conexion()
        if not conexion: return out

        try:
            cursor = conexion.cursor()
            hoy = date.today()

            # 1. Ventas y Pendientes (Agrupado para reducir consultas)
            cursor.execute("""
                SELECT 
                    COUNT(id_factura) FILTER (WHERE DATE(fecha) = %s AND estado != 'anulada'),
                    COALESCE(SUM(total) FILTER (WHERE DATE(fecha) = %s AND estado != 'anulada'), 0),
                    COUNT(id_factura) FILTER (WHERE estado IN ('pendiente', 'pendiente_pago'))
                FROM vita_manager_bd.factura
            """, (hoy, hoy))
            v_hoy, t_hoy, f_pend = cursor.fetchone()
            out.update({"ventas_hoy": v_hoy, "total_ventas_hoy": float(t_hoy), "facturas_pendientes": f_pend})

            # 2. Conteos Globales
            cursor.execute("""
                SELECT 
                    (SELECT COUNT(*) FROM vita_manager_bd.cliente),
                    (SELECT COUNT(*) FROM vita_manager_bd.producto)
            """)
            out["total_clientes"], out["total_productos"] = cursor.fetchone()

            # 3. Gestión de Stock (Agotados y Bajos)
            u = get_umbral_stock_bajo() or 10
            cursor.execute("""
                SELECT id_producto, TRIM(marca), stock 
                FROM vita_manager_bd.producto 
                WHERE stock < %s ORDER BY stock ASC
            """, (u,))
            bajos = cursor.fetchall()

            out["productos_agotados"] = [r for r in bajos if r[2] <= 0]
            out["productos_proximos_agotarse"] = [r for r in bajos if r[2] > 0]
            out["productos_stock_bajo"] = len(bajos)

            return out
        except Exception as e:
            print(f"Error Dashboard: {e}")
            return out
        finally:
            if conexion:
                conexion.close()

    def ventas_por_rango_fechas(self, fecha_desde, fecha_hasta):
        """Detalle de ventas (factura+venta) entre fechas. Retorna (fecha, cliente, producto, cant, total)."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return []
        try:
            cursor = conexion.cursor()
            c_cli = col_cliente_factura(cursor)
            c_fact = col_factura_venta(cursor)
            c_prod = col_producto_venta(cursor)
            cursor.execute(f"""
                SELECT f.fecha::date, TRIM(c.nombres || ' ' || COALESCE(c.apellidos,'')), p.marca, v.cantidad, v.total
                FROM vita_manager_bd.factura f
                JOIN vita_manager_bd.venta v ON v.{c_fact} = f.id_factura
                JOIN vita_manager_bd.cliente c ON c.id_cliente = f.{c_cli}
                JOIN vita_manager_bd.producto p ON p.id_producto = v.{c_prod}
                WHERE DATE(f.fecha) BETWEEN %s AND %s AND f.estado != 'anulada'
                ORDER BY f.fecha DESC, v.id_venta
            """, (fecha_desde, fecha_hasta))
            return cursor.fetchall()
        except Exception as e:
            print(f"Error ventas_por_rango_fechas: {e}")
            return []
        finally:
            if conexion:
                conexion.close()

    def facturas_por_vendedor(self, id_usuario):
        """Reporte filtrado por id_usuario o vendedor_id según esquema."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return []
        try:
            cursor = conexion.cursor()
            c_cli = col_cliente_factura(cursor)
            c_usr = col_usuario_factura(cursor)
            cursor.execute(f"""
                SELECT f.codigo, TRIM(c.nombres || ' ' || c.apellidos), f.fecha, f.total, f.estado
                FROM vita_manager_bd.factura f
                JOIN vita_manager_bd.cliente c ON c.id_cliente = f.{c_cli}
                WHERE f.{c_usr} = %s
                ORDER BY f.fecha DESC
            """, (id_usuario,))
            return cursor.fetchall()
        except Exception as e:
            print(f"Error facturas_por_vendedor: {e}")
            return []
        finally:
            if conexion:
                conexion.close()

    def facturas_por_cliente(self, id_cliente, fecha_desde=None, fecha_hasta=None):
        """Lista facturas/compras de un cliente. Opcionalmente filtra por rango de fechas."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return []
        try:
            cursor = conexion.cursor()
            c_cli = col_cliente_factura(cursor)
            if fecha_desde and fecha_hasta:
                cursor.execute(f"""
                    SELECT f.codigo, f.fecha, f.total, f.estado
                    FROM vita_manager_bd.factura f
                    WHERE f.{c_cli} = %s
                      AND DATE(f.fecha) BETWEEN %s AND %s
                      AND f.estado != 'anulada'
                    ORDER BY f.fecha DESC
                """, (id_cliente, fecha_desde, fecha_hasta))
            else:
                cursor.execute(f"""
                    SELECT f.codigo, f.fecha, f.total, f.estado
                    FROM vita_manager_bd.factura f
                    WHERE f.{c_cli} = %s AND f.estado != 'anulada'
                    ORDER BY f.fecha DESC
                """, (id_cliente,))
            return cursor.fetchall()
        except Exception as e:
            print(f"Error facturas_por_cliente: {e}")
            return []
        finally:
            if conexion:
                conexion.close()

    def clientes_frecuentes(self):
        """Ranking de clientes por cantidad de facturas."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return []
        try:
            cursor = conexion.cursor()
            c_cli = col_cliente_factura(cursor)
            cursor.execute(f"""
                SELECT c.id_cliente, c.nombres, c.apellidos, COUNT(f.id_factura)::INTEGER
                FROM vita_manager_bd.factura f
                JOIN vita_manager_bd.cliente c ON f.{c_cli} = c.id_cliente
                WHERE f.estado != 'anulada'
                GROUP BY c.id_cliente, c.nombres, c.apellidos
                ORDER BY 4 DESC LIMIT 10
            """)
            return cursor.fetchall()
        except Exception as e:
            print(f"Error clientes_frecuentes: {e}")
            return []
        finally:
            if conexion:
                conexion.close()

    def listar_todos_productos_stock(self):
        """Lista productos ordenados por stock (menor primero) para alerta de inventario."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return []
        try:
            cursor = conexion.cursor()
            cursor.execute("SELECT id_producto, marca, stock, precio FROM vita_manager_bd.producto ORDER BY stock ASC")
            return cursor.fetchall()
        except Exception as e:
            print(f"Error listar_todos_productos_stock: {e}")
            return []
        finally:
            if conexion:
                conexion.close()

    def productos_mas_vendidos(self, limite=10):
        """Top productos más vendidos por cantidad."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return []
        try:
            cursor = conexion.cursor()
            c_prod = col_producto_venta(cursor)
            cursor.execute(f"""
                SELECT p.marca, COALESCE(SUM(v.cantidad), 0)::INTEGER as total
                FROM vita_manager_bd.venta v
                JOIN vita_manager_bd.producto p ON v.{c_prod} = p.id_producto
                GROUP BY p.id_producto, p.marca ORDER BY total DESC LIMIT %s
            """, (limite,))
            return cursor.fetchall()
        except Exception as e:
            print(f"Error productos_mas_vendidos: {e}")
            return []
        finally:
            if conexion:
                conexion.close()

    def reporte_diario_datos(self, fecha=None):
        """
        Datos para el Reporte Diario del vendedor.
        Retorna dict con: caja, ventas, cobros, facturas_pendientes, movimientos, abonos_por_cliente.
        """
        from datetime import date
        f = fecha if isinstance(fecha, date) else (date.fromisoformat(str(fecha)[:10]) if fecha else date.today())
        out = {
            "fecha": f,
            "caja": {"monto_inicial": 0, "ingresos": 0, "egresos": 0, "saldo_final": 0, "estado": "Sin abrir"},
            "ventas": {"total": 0, "cantidad_facturas": 0},
            "cobros": {"total": 0, "cantidad_abonos": 0},
            "facturas_pendientes": {"total_saldo": 0, "cantidad": 0},
            "movimientos": [],
            "abonos_por_cliente": [],
        }
        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return out
        try:
            cursor = conexion.cursor()
            c_cli = col_cliente_factura(cursor)
            c_usr = col_usuario_factura(cursor)

            # Caja del día
            cursor.execute("""
                SELECT caja_inicial, total_ingresos, total_egresos, caja_final, estado
                FROM vita_manager_bd.caja WHERE fecha = %s ORDER BY id_caja DESC LIMIT 1
            """, (f,))
            row_caja = cursor.fetchone()
            if row_caja:
                ini, ing, eg, fin, est = row_caja
                out["caja"] = {
                    "monto_inicial": float(ini or 0),
                    "ingresos": float(ing or 0),
                    "egresos": float(eg or 0),
                    "saldo_final": float(fin or 0) if fin else float(ini or 0) + float(ing or 0) - float(eg or 0),
                    "estado": (est or "").strip() or "cerrada",
                }

            # Ventas del día (facturas no anuladas) - resumen + detalle
            cursor.execute("""
                SELECT COUNT(id_factura), COALESCE(SUM(total), 0)
                FROM vita_manager_bd.factura
                WHERE DATE(fecha) = %s AND estado != 'anulada'
            """, (f,))
            v_cant, v_tot = cursor.fetchone()
            out["ventas"] = {"total": float(v_tot or 0), "cantidad_facturas": v_cant or 0, "detalle": []}
            cursor.execute(f"""
                SELECT f.codigo, TRIM(c.nombres || ' ' || COALESCE(c.apellidos, '')), f.total, f.fecha
                FROM vita_manager_bd.factura f
                JOIN vita_manager_bd.cliente c ON c.id_cliente = f.{c_cli}
                WHERE DATE(f.fecha) = %s AND f.estado != 'anulada'
                ORDER BY f.fecha ASC
            """, (f,))
            for r in cursor.fetchall():
                out["ventas"]["detalle"].append({
                    "codigo": (r[0] or "").strip(),
                    "cliente": (r[1] or "").strip() or "—",
                    "total": float(r[2] or 0),
                    "fecha": str(r[3])[:19] if r[3] else "",
                })

            # Cobros (abonos) del día - resumen + detalle
            cursor.execute("""
                SELECT COUNT(id_abono), COALESCE(SUM(monto), 0)
                FROM vita_manager_bd.abono WHERE DATE(fecha) = %s
            """, (f,))
            a_cant, a_tot = cursor.fetchone()
            out["cobros"] = {"total": float(a_tot or 0), "cantidad_abonos": a_cant or 0, "detalle": []}
            # Detectar columnas de abono (codigo vs codigo_comprobante, id_cliente vs cliente_id)
            cursor.execute("""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema='vita_manager_bd' AND table_name='abono'
                AND column_name IN ('id_factura', 'codigo', 'codigo_comprobante', 'id_cliente', 'cliente_id')
            """)
            cols_abono = {r[0] for r in cursor.fetchall()}
            tiene_id_factura = 'id_factura' in cols_abono
            col_codigo = 'codigo' if 'codigo' in cols_abono else ('codigo_comprobante' if 'codigo_comprobante' in cols_abono else 'id_abono::text')
            col_cli_abono = 'id_cliente' if 'id_cliente' in cols_abono else 'cliente_id'
            if tiene_id_factura:
                cursor.execute(f"""
                    SELECT a.{col_codigo}, TRIM(c.nombres || ' ' || COALESCE(c.apellidos, '')), a.monto, f.codigo
                    FROM vita_manager_bd.abono a
                    JOIN vita_manager_bd.cliente c ON c.id_cliente = a.{col_cli_abono}
                    LEFT JOIN vita_manager_bd.factura f ON f.id_factura = a.id_factura
                    WHERE DATE(a.fecha) = %s ORDER BY a.fecha ASC
                """, (f,))
            else:
                cursor.execute(f"""
                    SELECT a.{col_codigo}, TRIM(c.nombres || ' ' || COALESCE(c.apellidos, '')), a.monto
                    FROM vita_manager_bd.abono a
                    JOIN vita_manager_bd.cliente c ON c.id_cliente = a.{col_cli_abono}
                    WHERE DATE(a.fecha) = %s ORDER BY a.fecha ASC
                """, (f,))
            for r in cursor.fetchall():
                out["cobros"]["detalle"].append({
                    "codigo": (r[0] or "").strip(),
                    "cliente": (r[1] or "").strip() or "—",
                    "monto": float(r[2] or 0),
                    "factura": (r[3] or "").strip() if len(r) > 3 else "—",
                })

            # Incluir pagos completos (Pagar factura) que se registran en movimiento_caja, no en abono
            try:
                cursor.execute("""
                    SELECT column_name FROM information_schema.columns
                    WHERE table_schema='vita_manager_bd' AND table_name='movimiento_caja'
                """)
                cols_mc = {r[0] for r in cursor.fetchall()}
                col_tipo = 'tipo_movimiento' if 'tipo_movimiento' in cols_mc else 'tipo'
                col_desc = 'descripcion' if 'descripcion' in cols_mc else 'concepto'
                pk_mc = 'id_movimiento' if 'id_movimiento' in cols_mc else 'id_movimiento_caja'
                col_caja_mc = 'id_caja' if 'id_caja' in cols_mc else 'caja_id'
                cursor.execute(f"""
                    SELECT mc.{col_desc}, mc.monto
                    FROM vita_manager_bd.movimiento_caja mc
                    JOIN vita_manager_bd.caja c ON c.id_caja = mc.{col_caja_mc}
                    WHERE c.fecha = %s AND UPPER(mc.{col_tipo}) = 'INGRESO' AND mc.{col_desc} LIKE 'Pago Factura %%'
                    ORDER BY mc.{pk_mc} ASC
                """, (f,))
                for r in cursor.fetchall():
                    desc = (r[0] or "").strip()
                    monto = float(r[1] or 0)
                    cod_fac = desc.replace("Pago Factura ", "").strip() if desc.startswith("Pago Factura ") else "—"
                    cursor.execute(f"""
                        SELECT TRIM(c.nombres || ' ' || COALESCE(c.apellidos, ''))
                        FROM vita_manager_bd.factura f
                        JOIN vita_manager_bd.cliente c ON c.id_cliente = f.{c_cli}
                        WHERE f.codigo = %s
                    """, (cod_fac,))
                    row_cli = cursor.fetchone()
                    cliente = (row_cli[0] or "").strip() or "—" if row_cli else "—"
                    out["cobros"]["detalle"].append({
                        "codigo": "Pago",
                        "cliente": cliente,
                        "monto": monto,
                        "factura": cod_fac,
                    })
                    out["cobros"]["total"] += monto
                    out["cobros"]["cantidad_abonos"] = (out["cobros"].get("cantidad_abonos") or 0) + 1
            except Exception:
                pass

            # Facturas pendientes - resumen + detalle (estado pendiente o pendiente_pago según esquema)
            out["facturas_pendientes"]["detalle"] = []
            try:
                cursor.execute("""
                    SELECT column_name FROM information_schema.columns
                    WHERE table_schema='vita_manager_bd' AND table_name='abono' AND column_name='id_factura'
                """)
                if cursor.fetchone():
                    cursor.execute(f"""
                        SELECT f.codigo, TRIM(c.nombres || ' ' || COALESCE(c.apellidos, '')),
                               f.total, COALESCE(SUM(a.monto), 0), f.total - COALESCE(SUM(a.monto), 0)
                        FROM vita_manager_bd.factura f
                        JOIN vita_manager_bd.cliente c ON c.id_cliente = f.{c_cli}
                        LEFT JOIN vita_manager_bd.abono a ON a.id_factura = f.id_factura
                        WHERE f.estado IN ('pendiente', 'pendiente_pago')
                        GROUP BY f.id_factura, f.codigo, c.nombres, c.apellidos, f.total
                        HAVING f.total - COALESCE(SUM(a.monto), 0) > 0
                        ORDER BY f.codigo
                    """)
                    for r in cursor.fetchall():
                        total_f = float(r[2] or 0)
                        abonado = float(r[3] or 0)
                        saldo = float(r[4] or 0)
                        out["facturas_pendientes"]["detalle"].append({
                            "codigo": (r[0] or "").strip(),
                            "cliente": (r[1] or "").strip() or "—",
                            "total": total_f,
                            "abonado": abonado,
                            "saldo": saldo,
                        })
                    saldo_total = sum(x["saldo"] for x in out["facturas_pendientes"]["detalle"])
                    out["facturas_pendientes"]["total_saldo"] = saldo_total
                    out["facturas_pendientes"]["cantidad"] = len(out["facturas_pendientes"]["detalle"])
            except Exception as ex:
                import logging
                logging.getLogger(__name__).warning("Reporte diario: error en facturas pendientes: %s", ex)

            # Movimientos de caja del día
            try:
                cursor.execute("""
                    SELECT mc.tipo_movimiento, mc.descripcion, mc.monto
                    FROM vita_manager_bd.movimiento_caja mc
                    JOIN vita_manager_bd.caja c ON c.id_caja = mc.id_caja
                    WHERE c.fecha = %s ORDER BY mc.fecha ASC
                """, (f,))
                for r in cursor.fetchall():
                    tipo = (r[0] or "").strip().upper() if r[0] else ""
                    desc = (r[1] or "").strip() if len(r) > 1 and r[1] else ""
                    out["movimientos"].append({"tipo": tipo, "concepto": desc, "monto": float(r[2] or 0)})
            except Exception:
                cursor.execute("""
                    SELECT mc.tipo, mc.concepto, mc.monto
                    FROM vita_manager_bd.movimiento_caja mc
                    JOIN vita_manager_bd.caja c ON c.id_caja = mc.id_caja
                    WHERE c.fecha = %s ORDER BY mc.fecha ASC
                """, (f,))
                for r in cursor.fetchall():
                    out["movimientos"].append({
                        "tipo": (r[0] or "").strip().upper(),
                        "concepto": (r[1] or "").strip(),
                        "monto": float(r[2] or 0),
                    })

            # Abonos por cliente del día
            cursor.execute(f"""
                SELECT TRIM(c.nombres || ' ' || COALESCE(c.apellidos, '')), a.monto
                FROM vita_manager_bd.abono a
                JOIN vita_manager_bd.cliente c ON c.id_cliente = a.{col_cli_abono}
                WHERE DATE(a.fecha) = %s ORDER BY a.monto DESC
            """, (f,))
            for r in cursor.fetchall():
                out["abonos_por_cliente"].append({"cliente": (r[0] or "").strip() or "—", "monto": float(r[1] or 0)})

            return out
        except Exception as e:
            print(f"Error reporte_diario_datos: {e}")
            return out
        finally:
            if conexion:
                conexion.close()