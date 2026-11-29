-- Migración: Facturación escalable
-- Ejecutar UNA VEZ en la base de datos vita_manager (PostgreSQL).
-- Esquema: vita_manager_bd (tablas en singular)

SET search_path TO vita_manager_bd;

-- Tabla de factura (cabecera del pedido)
-- PK descriptiva: id_factura
CREATE TABLE IF NOT EXISTS factura (
    id_factura SERIAL PRIMARY KEY,
    codigo VARCHAR(20) UNIQUE NOT NULL,
    id_cliente INTEGER NOT NULL REFERENCES cliente(id_cliente),
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total DECIMAL(12, 2) NOT NULL,
    estado VARCHAR(20) DEFAULT 'pendiente_pago',
    metodo_pago VARCHAR(50) NULL,
    observaciones TEXT NULL
);

-- Vincular venta a factura (permite NULL para ventas antiguas)
ALTER TABLE venta ADD COLUMN IF NOT EXISTS id_factura INTEGER REFERENCES factura(id_factura);

-- Índices para consultas
CREATE INDEX IF NOT EXISTS idx_venta_id_factura ON venta(id_factura);
CREATE INDEX IF NOT EXISTS idx_factura_id_cliente ON factura(id_cliente);
CREATE INDEX IF NOT EXISTS idx_factura_estado ON factura(estado);
