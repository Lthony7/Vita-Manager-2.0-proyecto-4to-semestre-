"""
Módulo de Eventos - Registro de Auditoría VITA MANAGER.
Uso de columnas descriptivas según mapeo de base de datos.
"""
from Conexion.conexion_bd import ConexionDB


def registrar_evento(id_usuario, accion, modulo):
    """
    Registra un evento en la tabla de auditoría.

    :param id_usuario: ID descriptivo del usuario (usuario.id_usuario).
    :param accion: Descripción de la acción (truncado a 150 caracteres).
    :param modulo: Nombre del módulo (truncado a 80 caracteres).
    :return: True si fue exitoso, False en caso de error.
    """
    # Validaciones iniciales de contenido
    if not accion or not str(accion).strip():
        return False
    if not modulo or not str(modulo).strip():
        return False

    conexion = None
    try:
        conexion = ConexionDB.obtener_conexion()
        if conexion is None:
            return False

        cursor = conexion.cursor()

        # Se utiliza el id_usuario (1 por defecto si no hay sesión)
        usr = id_usuario if id_usuario is not None else 1

        # IMPORTANTE: Se aplica la nomenclatura descriptiva 'id_usuario'
        # según la relación: auditoria.id_usuario = usuario.id_usuario
        sql = """
            INSERT INTO vita_manager_bd.auditoria (id_usuario, detalle, modulo)
            VALUES (%s, %s, %s)
        """
        cursor.execute(sql, (usr, str(accion).strip()[:150], str(modulo).strip()[:80]))

        conexion.commit()  # Confirmación
        return True

    except Exception as e:
        # Lógica de rollback ante errores
        if conexion:
            try:
                conexion.rollback()
            except:
                pass
        return False

    finally:
        # Cierre forzado de recursos para evitar fugas
        if conexion:
            try:
                cursor.close()
                conexion.close()
            except:
                pass