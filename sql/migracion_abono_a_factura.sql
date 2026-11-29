-- Vincula abono a factura para que cada abono reduzca el saldo de una factura
-- Ejecutar UNA VEZ si la tabla abono no tiene id_factura

SET search_path TO vita_manager_bd;

ALTER TABLE abono ADD COLUMN IF NOT EXISTS id_factura INTEGER REFERENCES factura(id_factura);
CREATE INDEX IF NOT EXISTS idx_abono_id_factura ON abono(id_factura);
