-- Registro de auditoría (usuario, acción, módulo)
-- Ejecutar UNA VEZ en la base de datos vita_manager.
-- Esquema: vita_manager_bd (tabla auditoria en singular)

SET search_path TO vita_manager_bd;

-- PK descriptiva: id_auditoria. Alineado con 01_crear_tablas (id_usuario, detalle, modulo).
CREATE TABLE IF NOT EXISTS auditoria (
    id_auditoria SERIAL PRIMARY KEY,
    id_usuario INTEGER NOT NULL REFERENCES usuario(id_usuario),
    fecha TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    detalle TEXT NOT NULL,
    modulo VARCHAR(100) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_auditoria_id_usuario ON auditoria(id_usuario);
CREATE INDEX IF NOT EXISTS idx_auditoria_fecha ON auditoria(fecha);
CREATE INDEX IF NOT EXISTS idx_auditoria_modulo ON auditoria(modulo);
