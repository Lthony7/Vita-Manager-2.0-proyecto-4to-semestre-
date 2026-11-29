-- Abono: registro de pagos/abonos por cliente (código ABN-AAAA-NNNN)
-- Ejecutar UNA VEZ en la base de datos vita_manager.
-- Esquema: vita_manager_bd (tablas en singular)

SET search_path TO vita_manager_bd;

-- PK descriptiva: id_abono
CREATE TABLE IF NOT EXISTS abono (
    id_abono SERIAL PRIMARY KEY,
    codigo VARCHAR(20) UNIQUE NOT NULL,
    id_cliente INTEGER NOT NULL REFERENCES cliente(id_cliente),
    monto DECIMAL(12, 2) NOT NULL,
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    id_usuario INTEGER NULL REFERENCES usuario(id_usuario)
);

CREATE INDEX IF NOT EXISTS idx_abono_id_cliente ON abono(id_cliente);
CREATE INDEX IF NOT EXISTS idx_abono_codigo ON abono(codigo);
CREATE INDEX IF NOT EXISTS idx_abono_fecha ON abono(fecha);
