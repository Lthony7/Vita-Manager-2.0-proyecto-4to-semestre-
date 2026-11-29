"""
Módulo de Caja - Código Corregido.
Esquema: vita_manager_bd. Optimizado para id_usuario, id_caja e id_producto.
"""
from datetime import date
from Conexion.conexion_bd import ConexionDB


def _col_usuario_caja(cursor):
    """Detecta el nombre de la columna de usuario en la tabla caja."""
    try:
        cursor.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'vita_manager_bd' AND table_name = 'caja'
            AND column_name IN ('id_usuario', 'usuario_id')
        """)
        cols = [r[0] for r in cursor.fetchall()]
        # Priorizamos el nombre descriptivo del nuevo esquema
        return "id_usuario" if "id_usuario" in cols else "usuario_id"
    except:
        return "id_usuario"


def _cols_movimiento_caja(cursor):
    """Detecta columnas de movimiento_caja para asegurar integridad referencial."""
    try:
        cursor.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_schema = 'vita_manager_bd' AND table_name = 'movimiento_caja'
        """)
        cols = {r[0] for r in cursor.fetchall()}
        return {
            "tipo": "tipo_movimiento" if "tipo_movimiento" in cols else "tipo",
            "desc": "descripcion" if "descripcion" in cols else "concepto",
            "caja": "id_caja" if "id_caja" in cols else "caja_id",
            "pk": "id_movimiento" if "id_movimiento" in cols else "id_movimiento_caja",
            "usuario": "id_usuario" if "id_usuario" in cols else "usuario_id",
        }
    except:
        return {"tipo": "tipo_movimiento", "desc": "descripcion", "caja": "id_caja", "pk": "id_movimiento",
                "usuario": "id_usuario"}


class Caja:
    def _fecha_a_date(self, fecha):
        if fecha is None: return date.today()
        if isinstance(fecha, date): return fecha
        if isinstance(fecha, str): return date.fromisoformat(fecha.strip()[:10])
        return date.today()

    def caja_abierta(self, fecha=None):
        """Retorna datos de caja abierta usando nombres descriptivos."""
        f = self._fecha_a_date(fecha)
        conexion = ConexionDB.obtener_conexion()
        if not conexion: return None
        try:
            cursor = conexion.cursor()
            col_u = _col_usuario_caja(cursor)
            # Buscamos por id_caja y estado abierto
            cursor.execute(f"""
                SELECT id_caja, fecha, {col_u}, caja_inicial, total_ingresos, total_egresos, caja_final, estado, fecha_cierre
                FROM vita_manager_bd.caja WHERE fecha = %s AND estado = 'abierta' LIMIT 1
            """, (f,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conexion.close()

    def caja_abierta_hoy(self):
        return self.caja_abierta(date.today())

    def caja_hoy_estado(self, fecha=None):
        """Retorna la fila de caja para la fecha indicada (cualquier estado) o None."""
        f = self._fecha_a_date(fecha)
        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return None
        try:
            cursor = conexion.cursor()
            col_u = _col_usuario_caja(cursor)
            cursor.execute(f"""
                SELECT id_caja, fecha, {col_u}, caja_inicial, total_ingresos, total_egresos, caja_final, estado, fecha_cierre
                FROM vita_manager_bd.caja WHERE fecha = %s ORDER BY id_caja DESC LIMIT 1
            """, (f,))
            return cursor.fetchone()
        finally:
            cursor.close()
            conexion.close()

    def obtener_caja_por_fecha(self, fecha=None):
        """Alias de caja_abierta para compatibilidad con puede_operar_caja."""
        return self.caja_abierta(fecha)

    def abrir_caja(self, fecha=None, id_usuario=None, caja_inicial=0):
        """Abre la caja vinculándola al id_usuario descriptivo."""
        f = self._fecha_a_date(fecha)
        monto_ini = float(caja_inicial or 0)

        # Usar caja_hoy_estado (misma lógica que la UI) para evitar inconsistencia:
        # si la UI muestra CERRADA, debe poder abrirse
        fila_reciente = self.caja_hoy_estado(f)
        if fila_reciente:
            estado_reciente = (fila_reciente[7] or "").strip().lower()
            if estado_reciente == "abierta":
                return False, "Ya existe una caja abierta para hoy."

        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return False, "Error de conexión."
        try:
            cursor = conexion.cursor()
            col_u = _col_usuario_caja(cursor)
            # Cerrar filas huérfanas con estado abierta (por si hubo inconsistencia)
            cursor.execute(
                """UPDATE vita_manager_bd.caja SET estado = 'cerrada', fecha_cierre = CURRENT_TIMESTAMP
                   WHERE fecha = %s AND estado = 'abierta'""",
                (f,)
            )
            # Insertar con RETURNING id_caja para obtener la llave primaria descriptiva
            cursor.execute(f"""
                INSERT INTO vita_manager_bd.caja (fecha, {col_u}, caja_inicial, total_ingresos, total_egresos, estado)
                VALUES (%s, %s, %s, 0, 0, 'abierta') RETURNING id_caja
            """, (f, id_usuario or 1, monto_ini))
            caja_id = cursor.fetchone()[0]
            conexion.commit()
            return True, caja_id
        except Exception as e:
            conexion.rollback()
            return False, str(e)
        finally:
            conexion.close()

    def registrar_movimiento(self, id_caja, tipo, concepto, monto, id_usuario=None):
        """Registra un movimiento (Ingreso/Egreso) actualizando los totales."""
        tipo_raw = (tipo or "").strip().upper()
        if tipo_raw not in ("INGRESO", "EGRESO"): return False, "Tipo inválido."
        tipo_db = tipo_raw.lower()  # CHECK en BD suele usar 'ingreso'/'egreso'

        conexion = ConexionDB.obtener_conexion()
        if not conexion: return False, "Error de conexión."
        try:
            cursor = conexion.cursor()
            mc = _cols_movimiento_caja(cursor)

            # Probar 'ingreso'/'egreso'; si falla por CHECK UPPERCASE, intentar con mayúsculas
            for valor_tipo in (tipo_db, tipo_raw):
                try:
                    cursor.execute(f"""
                        INSERT INTO vita_manager_bd.movimiento_caja ({mc['caja']}, {mc['usuario']}, {mc['tipo']}, monto, {mc['desc']})
                        VALUES (%s, %s, %s, %s, %s) RETURNING {mc['pk']}
                    """, (id_caja, id_usuario or 1, valor_tipo, float(monto), concepto or ""))
                    break
                except Exception as ins_err:
                    if valor_tipo == tipo_raw:
                        raise ins_err
            mov_id = cursor.fetchone()[0]

            # 2. Actualizar Totales en la tabla Caja usando id_caja
            col_total = "total_ingresos" if tipo_raw == "INGRESO" else "total_egresos"
            cursor.execute(f"UPDATE vita_manager_bd.caja SET {col_total} = {col_total} + %s WHERE id_caja = %s",
                           (monto, id_caja))

            conexion.commit()
            return True, mov_id
        except Exception as e:
            conexion.rollback()
            return False, str(e)
        finally:
            conexion.close()

    def cerrar_caja(self, id_caja):
        """Calcula el saldo final y cierra la caja por su id_caja descriptivo."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return False, "Error de conexión."
        cursor = None
        try:
            cursor = conexion.cursor()
            cursor.execute(
                "SELECT caja_inicial, total_ingresos, total_egresos, estado FROM vita_manager_bd.caja WHERE id_caja = %s",
                (id_caja,))
            res = cursor.fetchone()
            if not res:
                return False, "No existe la caja especificada."
            if (res[3] or "").strip().lower() == "cerrada":
                return False, "La caja ya está cerrada."

            saldo_f = float(res[0]) + float(res[1]) - float(res[2])
            cursor.execute("""
                UPDATE vita_manager_bd.caja 
                SET caja_final = %s, estado = 'cerrada', fecha_cierre = CURRENT_TIMESTAMP 
                WHERE id_caja = %s
            """, (saldo_f, id_caja))
            conexion.commit()
            return True, saldo_f
        except Exception as e:
            conexion.rollback()
            return False, str(e)
        finally:
            if cursor:
                cursor.close()
            conexion.close()

    def listar_movimientos(self, id_caja):
        """Lista todos los movimientos asociados a un id_caja descriptivo."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion: return []
        try:
            cursor = conexion.cursor()
            mc = _cols_movimiento_caja(cursor)
            cursor.execute(f"""
                SELECT {mc['pk']}, {mc['tipo']}, {mc['desc']}, monto, fecha 
                FROM vita_manager_bd.movimiento_caja WHERE {mc['caja']} = %s ORDER BY fecha ASC
            """, (id_caja,))
            return cursor.fetchall()
        except Exception as e:
            print(f"Error listar_movimientos: {e}")
            return []
        finally:
            conexion.close()

    def listar_cajas_recientes(self, dias=7):
        """Lista cajas de los últimos días. Retorna [(fecha, caja_inicial, ingresos, egresos, caja_final, estado, fecha_cierre), ...]"""
        conexion = ConexionDB.obtener_conexion()
        if not conexion:
            return []
        try:
            cursor = conexion.cursor()
            cursor.execute("""
                SELECT fecha, caja_inicial, total_ingresos, total_egresos, caja_final, estado, fecha_cierre
                FROM vita_manager_bd.caja 
                WHERE fecha >= CURRENT_DATE - %s
                ORDER BY fecha DESC
                LIMIT 20
            """, (dias,))
            return cursor.fetchall()
        except Exception:
            return []
        finally:
            if conexion:
                conexion.close()


# --- Funciones de Utilidad para la Interfaz ---
def hay_caja_abierta_hoy():
    return Caja().caja_abierta_hoy() is not None


def puede_operar_caja():
    """Valida si es posible realizar transacciones (Ventas/Gastos) hoy."""
    modelo = Caja()
    fila_hoy = modelo.caja_hoy_estado()
    if fila_hoy and (fila_hoy[7] or "").strip().lower() == "cerrada":
        return False, "La caja del día ya está cerrada. Debe abrir una nueva caja para operar."
    fila = modelo.obtener_caja_por_fecha(date.today())
    if not fila:
        return False, "Debe abrir la caja primero para poder registrar ventas."
    return True, None