-- 30 Productos lácteos
-- Ejecutar después de 01_crear_tablas.sql

SET search_path TO vita_manager_bd;

INSERT INTO vita_manager_bd.producto (marca, precio, stock) VALUES
('Leche Entera 1L', 1.20, 500),
('Leche Deslactosada 1L', 1.40, 400),
('Leche Light 1L', 1.30, 350),
('Yogur Natural 500ml', 2.00, 200),
('Yogur Fresa 500ml', 2.20, 250),
('Yogur Mora 500ml', 2.20, 250),
('Queso Fresco 500g', 3.50, 150),
('Queso Mozzarella 500g', 4.00, 180),
('Queso Cheddar 500g', 4.50, 120),
('Queso Parmesano 250g', 5.00, 100),
('Mantequilla 250g', 2.50, 200),
('Crema de Leche 250ml', 1.80, 220),
('Crema Agria 250ml', 2.00, 180),
('Leche en Polvo 400g', 6.00, 90),
('Leche en Polvo Deslactosada 400g', 6.50, 80),
('Yogur Griego 200ml', 1.80, 150),
('Yogur Bebible 1L', 3.00, 120),
('Queso Ricotta 250g', 3.20, 100),
('Queso Azul 200g', 5.50, 70),
('Queso Gouda 500g', 4.80, 110),
('Helado Vainilla 1L', 4.00, 90),
('Helado Chocolate 1L', 4.00, 90),
('Helado Fresa 1L', 4.00, 90),
('Leche Condensada 397g', 2.80, 150),
('Leche Evaporada 410g', 2.50, 160),
('Flan de Leche 100g', 1.00, 200),
('Postre de Yogur 100g', 1.20, 180),
('Queso Manchego 500g', 6.00, 70),
('Queso Suizo 500g', 6.50, 60),
('Queso Brie 200g', 7.00, 50);
