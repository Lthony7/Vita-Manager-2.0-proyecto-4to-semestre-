-- Migración: unidad_medida en producto (Unidad, Caja, Kg, Litro, etc.)
-- Ejecutar UNA VEZ. Esquema: vita_manager_bd

SET search_path TO vita_manager_bd;

ALTER TABLE vita_manager_bd.producto ADD COLUMN IF NOT EXISTS unidad_medida VARCHAR(30) DEFAULT 'Unidad';

UPDATE vita_manager_bd.producto SET unidad_medida = 'Unidad' WHERE unidad_medida IS NULL OR unidad_medida = '';

COMMENT ON COLUMN vita_manager_bd.producto.unidad_medida IS 'Unidad de medida: Unidad, Caja, Kg, Litro, Gramo, ml, Paquete, etc.';
