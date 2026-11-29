-- Migración: columna activo para baja lógica de clientes
-- Los clientes con activo=false no se eliminan de la BD, solo se ocultan del listado.
-- Ejecutar UNA VEZ. Esquema: vita_manager_bd.

SET search_path TO vita_manager_bd;

ALTER TABLE vita_manager_bd.cliente ADD COLUMN IF NOT EXISTS activo BOOLEAN DEFAULT true;
UPDATE vita_manager_bd.cliente SET activo = true WHERE activo IS NULL;

CREATE INDEX IF NOT EXISTS idx_cliente_activo ON vita_manager_bd.cliente(activo);
