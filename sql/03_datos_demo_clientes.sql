-- ============================================================
-- VITA MANAGER - Datos de demostración: 30 cliente ficticios
-- Ejecutar después de migracion_clientes_telefono_direccion.sql. Esquema: vita_manager_bd
-- ============================================================

SET search_path TO vita_manager_bd;

-- Opcional: descomentar para reemplazar cliente (¡borra datos existentes y puede fallar si hay venta/factura!)
-- DELETE FROM venta; DELETE FROM factura; DELETE FROM cliente;

INSERT INTO cliente (cedula, nombres, apellidos, telefono, direccion) VALUES
('0912345678', 'Juan Carlos', 'Pérez Rodríguez', '04-2781234', 'Av. principal y 15 de Octubre, La Libertad, Santa Elena'),
('0923456789', 'María Fernanda', 'González López', '04-2782345', 'Calle 10 de Agosto 234, Salinas, Santa Elena'),
('0934567890', 'Luis Alberto', 'Martínez Sánchez', '04-2783456', 'Barrio Santa Rosa, Manabí 101, Santa Elena'),
('0945678901', 'Ana Lucía', 'Ramírez Torres', '04-2784567', 'Av. del Mar 45, La Libertad, Santa Elena'),
('0956789012', 'Carlos Andrés', 'Vargas Mora', '04-2785678', 'Calle Olmedo 78, Salinas, Santa Elena'),
('0967890123', 'Rosa Elena', 'Díaz Castro', '04-2786789', 'Sector Anconcito, vía a la costa, Santa Elena'),
('0978901234', 'Pedro José', 'Herrera Núñez', '04-2787890', 'Comuna Montañita, Santa Elena'),
('0989012345', 'Carmen Gloria', 'Silva Reyes', '04-2788901', 'Av. 9 de Octubre 120, La Libertad, Santa Elena'),
('0990123456', 'Francisco Xavier', 'Mendoza Paz', '04-2789012', 'Barrio José Luis Tamayo, Santa Elena'),
('0901234567', 'Patricia Isabel', 'Rojas Vega', '04-2790123', 'Calle Malecón 56, Salinas, Santa Elena'),
('0913456789', 'Roberto Antonio', 'Guerrero Flores', '04-2791234', 'Cooperativa Santa Elena, manzana 5, Santa Elena'),
('0924567890', 'Sandra Margarita', 'Castro Medina', '04-2792345', 'Parroquia Chanduy, Santa Elena'),
('0935678901', 'Miguel Ángel', 'Ortiz Ruiz', '04-2793456', 'Av. 2 de Agosto 89, La Libertad, Santa Elena'),
('0946789012', 'Lucía Beatriz', 'Navarro Jiménez', '04-2794567', 'Sector Ballenita, Santa Elena'),
('0957890123', 'José Luis', 'Peña Cordova', '04-2795678', 'Calle 5 de Junio 34, Salinas, Santa Elena'),
('0968901234', 'Elena Rosa', 'Acosta Parra', '04-2796789', 'Comuna Valdivia, Santa Elena'),
('0979012345', 'Antonio Miguel', 'Figueroa Salazar', '04-2797890', 'Av. principal, La Libertad, Santa Elena'),
('0980123456', 'Gloria Inés', 'Ríos Cabrera', '04-2798901', 'Barrio San Pablo 67, Santa Elena'),
('0991234567', 'Fernando David', 'Espinoza León', '04-2799012', 'Parroquia Colonche, Santa Elena'),
('0902345678', 'Mónica Patricia', 'Benítez Solís', '04-2800123', 'Malecón Escénico 12, Salinas, Santa Elena'),
('0914567890', 'Ricardo Alfredo', 'Palacios Paredes', '04-2801234', 'Cooperativa Brisas del Mar, Santa Elena'),
('0925678901', 'Claudia Andrea', 'Quintero Naranjo', '04-2802345', 'Calle 15 de Septiembre 200, La Libertad, Santa Elena'),
('0936789012', 'Daniel Ernesto', 'Salazar Carpio', '04-2803456', 'Sector Ayangue, Santa Elena'),
('0947890123', 'Verónica Cecilia', 'Vélez Ponce', '04-2804567', 'Av. del Pacífico 78, Salinas, Santa Elena'),
('0958901234', 'Andrés Felipe', 'Córdova Mejía', '04-2805678', 'Barrio Santa Elena centro 45, Santa Elena'),
('0969012345', 'Laura Cristina', 'Burgos Tapia', '04-2806789', 'Parroquia Manglaralto, Santa Elena'),
('0970123456', 'Pablo Sebastián', 'Aguilar Lara', '04-2807890', 'Calle 24 de Mayo 156, La Libertad, Santa Elena'),
('0981234567', 'Diana Carolina', 'Paredes Freire', '04-2808901', 'Sector Olón, Santa Elena'),
('0992345678', 'Jorge Eduardo', 'Zambrano Valencia', '04-2809012', 'Av. 10 de Agosto 90, Salinas, Santa Elena'),
('0903456789', 'Katherine Nicole', 'Suárez Haro', '04-2810123', 'Cooperativa San Antonio, Santa Elena');
