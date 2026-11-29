-- Usuarios del sistema: 2 Administradores, 2 Vendedores, 1 Bodeguero
-- Ejecutar después de 01_crear_tablas.sql

SET search_path TO vita_manager_bd;

DELETE FROM vita_manager_bd.usuario WHERE username IN ('Admin', 'Admin2', 'ana.martinez', 'pedro.gomez', 'roberto.vega');

INSERT INTO vita_manager_bd.usuario (username, password, rol, nombres, apellidos) VALUES
('Admin', '12345', 'Administrador', 'Samuel', 'Espinel'),
('Admin2', '123456', 'Administrador', 'Luis', 'Reyes');

INSERT INTO vita_manager_bd.usuario (username, password, rol, nombres, apellidos) VALUES
('ana.martinez', 'vend2024', 'Vendedor', 'Ana', 'Martínez'),
('pedro.gomez', 'ventas01', 'Vendedor', 'Pedro', 'Gómez');

INSERT INTO vita_manager_bd.usuario (username, password, rol, nombres, apellidos) VALUES
('roberto.vega', 'bodega24', 'Bodega', 'Roberto', 'Vega');
