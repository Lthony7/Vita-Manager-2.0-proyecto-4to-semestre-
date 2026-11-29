-- Asegura que la tabla venta tenga la columna id_factura (o factura_id si es legacy)
-- Ejecutar si aparece: "no existe la columna id_factura en la relación venta"

SET search_path TO vita_manager_bd;

-- Si existe factura_id, renombrar a id_factura
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns 
               WHERE table_schema = 'vita_manager_bd' AND table_name = 'venta' AND column_name = 'factura_id') THEN
        ALTER TABLE venta RENAME COLUMN factura_id TO id_factura;
    END IF;
END $$;

-- Si no existe ninguna, añadir id_factura (requiere tabla factura)
ALTER TABLE venta ADD COLUMN IF NOT EXISTS id_factura INTEGER REFERENCES factura(id_factura);
CREATE INDEX IF NOT EXISTS idx_venta_id_factura ON venta(id_factura);
