-- Añadir teléfono y dirección a cliente (para datos completos de demostración)
-- Ejecutar: \i sql/migracion_clientes_telefono_direccion.sql
-- Esquema: vita_manager_bd

SET search_path TO vita_manager_bd;

ALTER TABLE cliente
  ADD COLUMN IF NOT EXISTS telefono VARCHAR(30),
  ADD COLUMN IF NOT EXISTS direccion VARCHAR(250);

COMMENT ON COLUMN cliente.telefono IS 'Teléfono de contacto';
COMMENT ON COLUMN cliente.direccion IS 'Dirección (ej. Santa Elena)';
