-- Caja: apertura/cierre diario y movimientos (ingresos/egresos)
-- Ejecutar UNA VEZ en la base de datos vita_manager.
-- Esquema: vita_manager_bd
-- Requiere: usuario (id_usuario), creado en 01_crear_tablas.sql

SET search_path TO vita_manager_bd;

CREATE TABLE IF NOT EXISTS caja (
    id_caja SERIAL PRIMARY KEY,
    fecha DATE NOT NULL UNIQUE,
    id_usuario INTEGER NULL REFERENCES usuario(id_usuario),
    caja_inicial DECIMAL(10, 2) NOT NULL,
    total_ingresos DECIMAL(10, 2) DEFAULT 0,
    total_egresos DECIMAL(10, 2) DEFAULT 0,
    caja_final DECIMAL(10, 2),
    estado VARCHAR(20) DEFAULT 'abierta',
    fecha_cierre TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_caja_fecha ON caja(fecha);
CREATE INDEX IF NOT EXISTS idx_caja_estado ON caja(estado);
CREATE INDEX IF NOT EXISTS idx_caja_id_usuario ON caja(id_usuario);

-- PK descriptiva: id_movimiento
CREATE TABLE IF NOT EXISTS movimiento_caja (
    id_movimiento SERIAL PRIMARY KEY,
    id_caja INTEGER NOT NULL REFERENCES caja(id_caja),
    tipo_movimiento VARCHAR(10) NOT NULL CHECK (tipo_movimiento IN ('INGRESO', 'EGRESO')),
    monto DECIMAL(10, 2) NOT NULL,
    descripcion TEXT,
    id_usuario INTEGER NULL REFERENCES usuario(id_usuario),
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_movimiento_caja_id_caja ON movimiento_caja(id_caja);
CREATE INDEX IF NOT EXISTS idx_movimiento_caja_tipo ON movimiento_caja(tipo_movimiento);
CREATE INDEX IF NOT EXISTS idx_movimiento_caja_fecha ON movimiento_caja(fecha);
