-- ============================================================
-- VITA MANAGER - Datos de demostración: usuario iniciales
-- Ejecutar después de 01_crear_tablas.sql. Esquema: vita_manager_bd
-- ============================================================

SET search_path TO vita_manager_bd;

-- Evitar duplicados si se re-ejecuta (opcional)
-- DELETE FROM usuario WHERE username IN ('admin', 'vendedor', 'bodega');

INSERT INTO usuario (username, password, rol, nombres, apellidos) VALUES
('admin', 'admin', 'Administrador', 'Samuel', 'Espinel'),
('vendedor', 'vendedor', 'Vendedor', 'María', 'Vendedora'),
('bodega', 'bodega', 'Bodega', 'Carlos', 'Bodega');
