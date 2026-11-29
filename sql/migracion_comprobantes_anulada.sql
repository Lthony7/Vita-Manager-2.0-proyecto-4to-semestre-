-- Migración: Comprobante de pago/voucher y soporte para factura anulada
-- Ejecutar UNA VEZ después de migracion_facturas.sql
-- Esquema: vita_manager_bd

SET search_path TO vita_manager_bd;

-- Columna para guardar ruta del comprobante (transferencia) o voucher (tarjeta)
ALTER TABLE factura ADD COLUMN IF NOT EXISTS comprobante_ruta VARCHAR(500) NULL;

-- El estado 'anulada' ya es válido (VARCHAR(20)); no requiere cambio de esquema.
-- Comentario: las facturas eliminadas por el administrador pasan a estado 'anulada'.
