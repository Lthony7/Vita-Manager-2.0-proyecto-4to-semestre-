-- ============================================================
-- VITA MANAGER - Datos de demostración: 50 producto lácteos
-- Ejecutar después de 01_crear_tablas.sql. Esquema: vita_manager_bd
-- ============================================================

SET search_path TO vita_manager_bd;

-- Opcional: descomentar la siguiente línea para resetear producto (¡borra datos existentes!)
-- TRUNCATE TABLE venta, factura RESTRICT; DELETE FROM producto;

INSERT INTO producto (marca, stock, precio) VALUES
-- Leches
('Leche entera UHT 1L (funda)', 120, 0.96),
('Leche descremada UHT 1L', 80, 1.05),
('Leche semidescremada 1L', 90, 1.02),
('Leche entera pasteurizada 1L', 60, 1.15),
('Leche sabor chocolate 1L', 70, 1.25),
('Leche con vitaminas 1L', 85, 1.18),
('Leche deslactosada 1L', 55, 1.45),
('Leche en polvo entera 400g', 100, 4.20),
('Leche en polvo descremada 400g', 75, 3.90),
('Leche condensada 395g', 110, 2.10),
('Leche evaporada 370ml', 95, 1.85),
-- Yogures
('Yogurt natural entero 1L', 65, 1.65),
('Yogurt natural light 1L', 58, 1.72),
('Yogurt sabor fresa 1L', 72, 1.80),
('Yogurt sabor durazno 1L', 68, 1.80),
('Yogurt sabor mora 900g', 62, 1.75),
('Yogurt griego natural 170g', 88, 0.95),
('Yogurt bebible sabor frutas 200ml', 150, 0.55),
('Yogurt con cereal 150g', 90, 0.85),
('Yogurt sin lactosa 1L', 45, 2.15),
-- Quesos
('Queso fresco tipo costeño 200g', 85, 1.90),
('Queso fresco tipo andino 250g', 78, 2.20),
('Queso mozzarella rallado 200g', 70, 2.85),
('Queso mozzarella en barra 400g', 55, 4.50),
('Queso crema tipo Philadelphia 190g', 65, 2.95),
('Queso crema untable light 190g', 52, 3.10),
('Queso maduro tipo gouda 200g', 60, 3.25),
('Queso maduro tipo edam 180g', 58, 3.40),
('Queso amarillo rebanado 100g', 95, 1.65),
('Queso blanco para freír 300g', 72, 2.55),
('Queso de hoja 150g', 48, 2.75),
-- Cremas y mantequillas
('Crema de leche 200ml', 80, 1.45),
('Crema de leche 500ml', 45, 3.20),
('Crema chantilly 250g', 40, 2.95),
('Mantequilla con sal 200g', 90, 2.35),
('Mantequilla sin sal 200g', 75, 2.50),
('Mantequilla light 200g', 65, 2.65),
('Margarina 500g', 85, 2.10),
-- Postres y dulces de leche
('Dulce de leche 400g', 70, 2.40),
('Flan de vainilla 90g', 120, 0.75),
('Flan de caramelo 90g', 115, 0.75),
('Arroz con leche 200g', 95, 1.05),
('Natilla 200g', 88, 1.35),
('Manjar blanco 350g', 62, 2.55),
-- Otros lácteos
('Requesón 250g', 50, 1.95),
('Cuajada 300g', 55, 2.15),
('Kumis natural 1L', 42, 1.85),
('Kefir natural 500ml', 38, 2.25),
('Leche de almendras 1L', 44, 2.95),
('Leche de soya 1L', 52, 1.75);
