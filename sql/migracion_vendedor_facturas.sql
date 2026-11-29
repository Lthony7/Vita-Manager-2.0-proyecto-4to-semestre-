-- Añadir vendedor a factura (para comisión y evidencia en factura)
-- Ejecutar UNA VEZ en la base de datos vita_manager.
-- Esquema: vita_manager_bd (tablas en singular)

SET search_path TO vita_manager_bd;

ALTER TABLE factura ADD COLUMN IF NOT EXISTS id_usuario INTEGER REFERENCES usuario(id_usuario);
CREATE INDEX IF NOT EXISTS idx_factura_id_usuario ON factura(id_usuario);
