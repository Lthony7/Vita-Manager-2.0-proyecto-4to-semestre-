-- Migración: Unificar claves foráneas al patrón id_<entidad>
-- Ejecutar UNA VEZ en la base de datos vita_manager (PostgreSQL).
-- Esquema: vita_manager_bd
--
-- Patrón: ON factura.id_cliente = cliente.id_cliente (no cliente_id = id)
-- Renombra columnas FK al formato descriptivo id_<tabla>

SET search_path TO vita_manager_bd;

-- Factura: cliente_id -> id_cliente, vendedor_id -> id_usuario
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'vita_manager_bd' AND table_name = 'factura' AND column_name = 'cliente_id') THEN
        ALTER TABLE factura RENAME COLUMN cliente_id TO id_cliente;
    END IF;
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'vita_manager_bd' AND table_name = 'factura' AND column_name = 'vendedor_id') THEN
        ALTER TABLE factura RENAME COLUMN vendedor_id TO id_usuario;
    END IF;
END $$;

-- Venta: factura_id -> id_factura, producto_id -> id_producto (si existen)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'vita_manager_bd' AND table_name = 'venta' AND column_name = 'factura_id') THEN
        ALTER TABLE venta RENAME COLUMN factura_id TO id_factura;
    END IF;
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'vita_manager_bd' AND table_name = 'venta' AND column_name = 'producto_id') THEN
        ALTER TABLE venta RENAME COLUMN producto_id TO id_producto;
    END IF;
END $$;

-- Caja: usuario_id -> id_usuario (esquema 07_caja)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'vita_manager_bd' AND table_name = 'caja' AND column_name = 'usuario_id') THEN
        ALTER TABLE caja RENAME COLUMN usuario_id TO id_usuario;
    END IF;
END $$;

-- Abono: cliente_id -> id_cliente, vendedor_id -> id_usuario (si tabla existe)
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'vita_manager_bd' AND table_name = 'abono') THEN
        IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'vita_manager_bd' AND table_name = 'abono' AND column_name = 'cliente_id') THEN
            ALTER TABLE abono RENAME COLUMN cliente_id TO id_cliente;
        END IF;
        IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'vita_manager_bd' AND table_name = 'abono' AND column_name = 'vendedor_id') THEN
            ALTER TABLE abono RENAME COLUMN vendedor_id TO id_usuario;
        END IF;
    END IF;
END $$;

-- Nota: Los índices existentes se actualizan automáticamente al renombrar columnas.
