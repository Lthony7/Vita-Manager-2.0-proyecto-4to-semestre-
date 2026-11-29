-- Migración: fecha_ingreso y proveedor en producto
-- Ejecutar UNA VEZ. Esquema: vita_manager_bd

SET search_path TO vita_manager_bd;

ALTER TABLE vita_manager_bd.producto ADD COLUMN IF NOT EXISTS fecha_ingreso TIMESTAMP DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE vita_manager_bd.producto ADD COLUMN IF NOT EXISTS proveedor VARCHAR(150);

-- Productos existentes sin fecha: usar fecha actual como referencia
UPDATE vita_manager_bd.producto SET fecha_ingreso = CURRENT_TIMESTAMP WHERE fecha_ingreso IS NULL;

CREATE INDEX IF NOT EXISTS idx_producto_proveedor ON vita_manager_bd.producto(proveedor);

COMMENT ON COLUMN vita_manager_bd.producto.fecha_ingreso IS 'Fecha en que el producto fue dado de alta en inventario';
COMMENT ON COLUMN vita_manager_bd.producto.proveedor IS 'Nombre del proveedor del producto';
