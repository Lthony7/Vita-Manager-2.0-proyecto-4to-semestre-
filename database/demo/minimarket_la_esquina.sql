-- TraceFlow: datos de demostración para un minimarket ecuatoriano.
-- Esquema objetivo: PostgreSQL de la aplicación web (public), migrado hasta 20261204_0017.
-- No ejecutar sobre el esquema heredado vita_manager_bd.
-- Requiere una única empresa existente con exactamente tres propietarios activos;
-- esos tres propietarios recibirán acceso también al minimarket demo.
-- La transacción completa se revierte ante cualquier error. Repetirla no duplica datos.

BEGIN;

DO $seed$
DECLARE
    v_company_id uuid := 'c73bcabe-38f7-4f21-8f71-c4f8f39e3e01';
    v_branch_id uuid := 'c73bcabe-38f7-4f21-8f71-c4f8f39e3e02';
    v_role_id uuid := 'c73bcabe-38f7-4f21-8f71-c4f8f39e3e03';
    v_source_company_id uuid;
    v_source_count integer;
    v_user_id uuid;
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM public.alembic_version WHERE version_num = '20261204_0017'
    ) THEN
        RAISE EXCEPTION 'El esquema TraceFlow debe estar migrado a 20261204_0017.';
    END IF;

    IF EXISTS (SELECT 1 FROM public.companies WHERE id = v_company_id) THEN
        RAISE NOTICE 'El minimarket demo ya existe; no se insertó ningún dato.';
        RETURN;
    END IF;
    IF EXISTS (SELECT 1 FROM public.companies WHERE trade_name = 'La Esquina Demo') THEN
        RAISE EXCEPTION 'Ya existe otra empresa llamada La Esquina Demo; revisa antes de continuar.';
    END IF;

    WITH candidates AS (
        SELECT c.id
        FROM public.companies c
        JOIN public.memberships m ON m.company_id = c.id AND m.status = 'active'
        JOIN public.users u ON u.id = m.user_id AND u.is_active IS TRUE
        JOIN public.membership_roles mr
          ON mr.membership_id = m.id AND mr.company_id = c.id
        JOIN public.roles r
          ON r.id = mr.role_id AND r.company_id = c.id AND r.code = 'owner'
        WHERE c.id <> v_company_id AND c.status = 'active'
        GROUP BY c.id
        HAVING count(DISTINCT m.user_id) = 3
    )
    SELECT (array_agg(id))[1], count(*)
    INTO v_source_company_id, v_source_count FROM candidates;
    IF v_source_count <> 1 THEN
        RAISE EXCEPTION 'Se requiere una única empresa con exactamente tres propietarios activos.';
    END IF;

    SELECT m.user_id INTO v_user_id
    FROM public.memberships m
    JOIN public.users u ON u.id = m.user_id AND u.is_active IS TRUE
    JOIN public.membership_roles mr
      ON mr.membership_id = m.id AND mr.company_id = m.company_id
    JOIN public.roles r
      ON r.id = mr.role_id AND r.company_id = m.company_id AND r.code = 'owner'
    WHERE m.company_id = v_source_company_id AND m.status = 'active'
    ORDER BY m.created_at, m.id
    LIMIT 1;

    INSERT INTO public.companies (id, legal_name, trade_name, tax_id, status)
    VALUES (v_company_id, 'Minimarket La Esquina (demostración)', 'La Esquina Demo', NULL, 'active');
    INSERT INTO public.branches (id, company_id, code, name, status)
    VALUES (v_branch_id, v_company_id, 'MATRIZ', 'Matriz Quito', 'active');

    INSERT INTO public.roles (id, company_id, code, name, description)
    VALUES (v_role_id, v_company_id, 'owner', 'Propietario', 'Responsable del minimarket de demostración');
    INSERT INTO public.memberships (id, company_id, user_id, status)
    SELECT gen_random_uuid(), v_company_id, m.user_id, 'active'
    FROM public.memberships m
    JOIN public.users u ON u.id = m.user_id AND u.is_active IS TRUE
    JOIN public.membership_roles mr
      ON mr.membership_id = m.id AND mr.company_id = m.company_id
    JOIN public.roles r
      ON r.id = mr.role_id AND r.company_id = m.company_id AND r.code = 'owner'
    WHERE m.company_id = v_source_company_id AND m.status = 'active';
    INSERT INTO public.membership_roles (membership_id, role_id, company_id)
    SELECT id, v_role_id, v_company_id FROM public.memberships
    WHERE company_id = v_company_id;
    INSERT INTO public.membership_branches (membership_id, branch_id, company_id)
    SELECT id, v_branch_id, v_company_id FROM public.memberships
    WHERE company_id = v_company_id;
    INSERT INTO public.role_permissions (role_id, permission_id)
    SELECT v_role_id, id FROM public.permissions;

    INSERT INTO public.product_categories (id, company_id, name, is_active)
    SELECT gen_random_uuid(), v_company_id, category_name, true
    FROM (VALUES
        ('Abarrotes'), ('Lácteos y refrigerados'), ('Panadería y desayuno'),
        ('Conservas y salsas'), ('Bebidas'), ('Snacks y dulces'),
        ('Limpieza del hogar'), ('Cuidado personal'), ('Mascotas'),
        ('Frutas y verduras')
    ) AS categories(category_name);

    INSERT INTO public.suppliers (id, company_id, name, tax_id, email, phone, address, is_active)
    SELECT gen_random_uuid(), v_company_id, name, NULL, email, NULL, address, true
    FROM (VALUES
        ('Abastos Sierra Demo', 'abastos.sierra@example.com', 'Quito, Pichincha'),
        ('Lácteos Andinos Demo', 'lacteos.andinos@example.com', 'Quito, Pichincha'),
        ('Bebidas Costa Demo', 'bebidas.costa@example.com', 'Guayaquil, Guayas'),
        ('Hogar y Limpieza Demo', 'hogar.limpieza@example.com', 'Quito, Pichincha'),
        ('Frescos del Barrio Demo', 'frescos.barrio@example.com', 'Quito, Pichincha')
    ) AS providers(name, email, address);

    INSERT INTO public.clients
        (id, company_id, document_type, document_number, full_name, email, phone, address, is_active)
    SELECT gen_random_uuid(), v_company_id, NULL, NULL, full_name, NULL, NULL, address, true
    FROM (VALUES
        ('Ana Lucía Paredes', 'Iñaquito, Quito'),
        ('Carlos Andrés Vega', 'La Carolina, Quito'),
        ('María Fernanda Cevallos', 'El Batán, Quito'),
        ('José Miguel Almeida', 'La Floresta, Quito'),
        ('Daniela Carolina Ortiz', 'La Mariscal, Quito'),
        ('Luis Fernando Espinoza', 'Jipijapa, Quito'),
        ('Paola Alejandra Sánchez', 'El Inca, Quito'),
        ('Jorge Sebastián Rojas', 'Cotocollao, Quito'),
        ('Verónica Isabel Mena', 'Carcelén, Quito'),
        ('Diego Mauricio Herrera', 'Calderón, Quito'),
        ('Patricia del Rocío Salazar', 'Conocoto, Quito'),
        ('Andrés Felipe Zambrano', 'Cumbayá, Quito'),
        ('Sofía Gabriela Torres', 'Tumbaco, Quito'),
        ('Ricardo Javier Mora', 'Ponceano, Quito'),
        ('Natalia Estefanía Pérez', 'San Carlos, Quito'),
        ('Miguel Ángel Acosta', 'Chillogallo, Quito'),
        ('Gabriela Belén Silva', 'La Magdalena, Quito'),
        ('Fernando David Molina', 'La Ecuatoriana, Quito'),
        ('Rosa Elena Bravo', 'La Mena, Quito'),
        ('Esteban Alejandro Ruiz', 'Quitumbe, Quito')
    ) AS customers(full_name, address);

    CREATE TEMP TABLE traceflow_demo_catalog (
        sku text PRIMARY KEY,
        name text NOT NULL,
        category_name text NOT NULL,
        supplier_name text NOT NULL,
        unit text NOT NULL,
        sale_price numeric(12,2) NOT NULL,
        cost_price numeric(12,2) NOT NULL,
        stock integer NOT NULL
    ) ON COMMIT DROP;

    INSERT INTO traceflow_demo_catalog
        (sku, name, category_name, supplier_name, unit, sale_price, cost_price, stock)
    VALUES
        ('MM-001', 'Arroz blanco 1 kg', 'Abarrotes', 'Abastos Sierra Demo', 'Funda', 1.75, 1.34, 38),
        ('MM-002', 'Azúcar blanca 1 kg', 'Abarrotes', 'Abastos Sierra Demo', 'Funda', 1.20, 0.92, 32),
        ('MM-003', 'Aceite vegetal 1 L', 'Abarrotes', 'Abastos Sierra Demo', 'Botella', 3.15, 2.52, 22),
        ('MM-004', 'Sal yodada 1 kg', 'Abarrotes', 'Abastos Sierra Demo', 'Funda', 0.75, 0.54, 27),
        ('MM-005', 'Harina de trigo 1 kg', 'Abarrotes', 'Abastos Sierra Demo', 'Funda', 1.25, 0.92, 18),
        ('MM-006', 'Fideos tallarín 400 g', 'Abarrotes', 'Abastos Sierra Demo', 'Funda', 1.05, 0.78, 34),
        ('MM-007', 'Lenteja seca 500 g', 'Abarrotes', 'Abastos Sierra Demo', 'Funda', 1.35, 1.04, 16),
        ('MM-008', 'Fréjol rojo 500 g', 'Abarrotes', 'Abastos Sierra Demo', 'Funda', 1.65, 1.25, 15),
        ('MM-009', 'Avena en hojuelas 500 g', 'Abarrotes', 'Abastos Sierra Demo', 'Funda', 1.80, 1.36, 8),
        ('MM-010', 'Maíz para canguil 500 g', 'Abarrotes', 'Abastos Sierra Demo', 'Funda', 1.20, 0.89, 0),
        ('MM-011', 'Panela granulada 500 g', 'Abarrotes', 'Abastos Sierra Demo', 'Funda', 1.50, 1.13, 19),
        ('MM-012', 'Café molido 200 g', 'Abarrotes', 'Abastos Sierra Demo', 'Paquete', 4.90, 3.76, 6),
        ('MM-013', 'Leche entera UHT 1 L', 'Lácteos y refrigerados', 'Lácteos Andinos Demo', 'Caja', 1.30, 1.04, 36),
        ('MM-014', 'Leche deslactosada UHT 1 L', 'Lácteos y refrigerados', 'Lácteos Andinos Demo', 'Caja', 1.85, 1.47, 23),
        ('MM-015', 'Yogur natural 1 L', 'Lácteos y refrigerados', 'Lácteos Andinos Demo', 'Botella', 2.40, 1.85, 18),
        ('MM-016', 'Yogur de fresa 200 ml', 'Lácteos y refrigerados', 'Lácteos Andinos Demo', 'Botella', 0.75, 0.56, 28),
        ('MM-017', 'Queso fresco 500 g', 'Lácteos y refrigerados', 'Lácteos Andinos Demo', 'Paquete', 3.40, 2.69, 16),
        ('MM-018', 'Mantequilla 200 g', 'Lácteos y refrigerados', 'Lácteos Andinos Demo', 'Paquete', 2.65, 2.08, 14),
        ('MM-019', 'Margarina 250 g', 'Lácteos y refrigerados', 'Lácteos Andinos Demo', 'Tarrina', 1.45, 1.10, 21),
        ('MM-020', 'Crema de leche 200 ml', 'Lácteos y refrigerados', 'Lácteos Andinos Demo', 'Caja', 1.20, 0.91, 7),
        ('MM-021', 'Huevos medianos 12 unidades', 'Lácteos y refrigerados', 'Frescos del Barrio Demo', 'Cubeta', 2.75, 2.22, 5),
        ('MM-022', 'Queso mozzarella 250 g', 'Lácteos y refrigerados', 'Lácteos Andinos Demo', 'Paquete', 3.20, 2.55, 0),
        ('MM-023', 'Pan de molde blanco 500 g', 'Panadería y desayuno', 'Abastos Sierra Demo', 'Funda', 2.15, 1.67, 25),
        ('MM-024', 'Pan de molde integral 500 g', 'Panadería y desayuno', 'Abastos Sierra Demo', 'Funda', 2.40, 1.86, 19),
        ('MM-025', 'Galletas de soda 200 g', 'Panadería y desayuno', 'Abastos Sierra Demo', 'Paquete', 1.10, 0.82, 32),
        ('MM-026', 'Cereal de maíz 300 g', 'Panadería y desayuno', 'Abastos Sierra Demo', 'Caja', 2.80, 2.17, 21),
        ('MM-027', 'Mermelada de fresa 300 g', 'Panadería y desayuno', 'Abastos Sierra Demo', 'Frasco', 2.10, 1.61, 17),
        ('MM-028', 'Miel de abeja 250 g', 'Panadería y desayuno', 'Abastos Sierra Demo', 'Frasco', 4.30, 3.35, 13),
        ('MM-029', 'Chocolate en polvo 200 g', 'Panadería y desayuno', 'Abastos Sierra Demo', 'Funda', 2.25, 1.75, 9),
        ('MM-030', 'Pan tostado 200 g', 'Panadería y desayuno', 'Abastos Sierra Demo', 'Paquete', 1.95, 1.49, 0),
        ('MM-031', 'Atún en agua 160 g', 'Conservas y salsas', 'Abastos Sierra Demo', 'Lata', 1.50, 1.16, 33),
        ('MM-032', 'Atún en aceite 160 g', 'Conservas y salsas', 'Abastos Sierra Demo', 'Lata', 1.55, 1.20, 24),
        ('MM-033', 'Sardinas en salsa de tomate 155 g', 'Conservas y salsas', 'Abastos Sierra Demo', 'Lata', 1.45, 1.09, 18),
        ('MM-034', 'Maíz dulce en lata 300 g', 'Conservas y salsas', 'Abastos Sierra Demo', 'Lata', 1.65, 1.26, 14),
        ('MM-035', 'Arvejas en conserva 300 g', 'Conservas y salsas', 'Abastos Sierra Demo', 'Lata', 1.55, 1.17, 6),
        ('MM-036', 'Pasta de tomate 200 g', 'Conservas y salsas', 'Abastos Sierra Demo', 'Sobre', 0.90, 0.68, 29),
        ('MM-037', 'Mayonesa 200 g', 'Conservas y salsas', 'Abastos Sierra Demo', 'Frasco', 1.85, 1.43, 7),
        ('MM-038', 'Salsa de tomate 200 g', 'Conservas y salsas', 'Abastos Sierra Demo', 'Frasco', 1.60, 1.21, 0),
        ('MM-039', 'Agua sin gas 500 ml', 'Bebidas', 'Bebidas Costa Demo', 'Botella', 0.50, 0.33, 58),
        ('MM-040', 'Agua sin gas 1.5 L', 'Bebidas', 'Bebidas Costa Demo', 'Botella', 0.90, 0.64, 44),
        ('MM-041', 'Gaseosa cola 500 ml', 'Bebidas', 'Bebidas Costa Demo', 'Botella', 0.85, 0.60, 45),
        ('MM-042', 'Gaseosa limón 500 ml', 'Bebidas', 'Bebidas Costa Demo', 'Botella', 0.85, 0.60, 29),
        ('MM-043', 'Gaseosa cola 1.35 L', 'Bebidas', 'Bebidas Costa Demo', 'Botella', 1.60, 1.23, 26),
        ('MM-044', 'Jugo de naranja 1 L', 'Bebidas', 'Bebidas Costa Demo', 'Caja', 1.75, 1.34, 17),
        ('MM-045', 'Néctar de durazno 200 ml', 'Bebidas', 'Bebidas Costa Demo', 'Caja', 0.60, 0.43, 8),
        ('MM-046', 'Té helado 500 ml', 'Bebidas', 'Bebidas Costa Demo', 'Botella', 1.10, 0.80, 18),
        ('MM-047', 'Bebida energética 250 ml', 'Bebidas', 'Bebidas Costa Demo', 'Lata', 1.65, 1.24, 4),
        ('MM-048', 'Agua con gas 500 ml', 'Bebidas', 'Bebidas Costa Demo', 'Botella', 0.70, 0.49, 0),
        ('MM-049', 'Papas fritas naturales 45 g', 'Snacks y dulces', 'Abastos Sierra Demo', 'Funda', 0.80, 0.55, 39),
        ('MM-050', 'Papas fritas picantes 45 g', 'Snacks y dulces', 'Abastos Sierra Demo', 'Funda', 0.80, 0.55, 25),
        ('MM-051', 'Chifles salados 80 g', 'Snacks y dulces', 'Abastos Sierra Demo', 'Funda', 1.20, 0.88, 23),
        ('MM-052', 'Maní salado 100 g', 'Snacks y dulces', 'Abastos Sierra Demo', 'Funda', 1.15, 0.84, 15),
        ('MM-053', 'Galletas de chocolate 100 g', 'Snacks y dulces', 'Abastos Sierra Demo', 'Paquete', 0.95, 0.69, 29),
        ('MM-054', 'Barra de cereal 30 g', 'Snacks y dulces', 'Abastos Sierra Demo', 'Unidad', 0.75, 0.53, 9),
        ('MM-055', 'Chocolate con leche 50 g', 'Snacks y dulces', 'Abastos Sierra Demo', 'Unidad', 1.20, 0.88, 6),
        ('MM-056', 'Caramelos surtidos 100 g', 'Snacks y dulces', 'Abastos Sierra Demo', 'Funda', 1.10, 0.77, 0),
        ('MM-057', 'Detergente en polvo 1 kg', 'Limpieza del hogar', 'Hogar y Limpieza Demo', 'Funda', 3.75, 2.91, 27),
        ('MM-058', 'Jabón para ropa 200 g', 'Limpieza del hogar', 'Hogar y Limpieza Demo', 'Barra', 0.95, 0.69, 33),
        ('MM-059', 'Suavizante de ropa 1 L', 'Limpieza del hogar', 'Hogar y Limpieza Demo', 'Botella', 2.85, 2.20, 16),
        ('MM-060', 'Lavavajillas líquido 500 ml', 'Limpieza del hogar', 'Hogar y Limpieza Demo', 'Botella', 1.90, 1.43, 21),
        ('MM-061', 'Cloro 1 L', 'Limpieza del hogar', 'Hogar y Limpieza Demo', 'Botella', 1.25, 0.92, 28),
        ('MM-062', 'Desinfectante de pisos 1 L', 'Limpieza del hogar', 'Hogar y Limpieza Demo', 'Botella', 2.25, 1.68, 20),
        ('MM-063', 'Esponjas de cocina 3 unidades', 'Limpieza del hogar', 'Hogar y Limpieza Demo', 'Paquete', 1.30, 0.94, 14),
        ('MM-064', 'Bolsas de basura 10 unidades', 'Limpieza del hogar', 'Hogar y Limpieza Demo', 'Paquete', 1.75, 1.30, 7),
        ('MM-065', 'Papel higiénico 4 rollos', 'Limpieza del hogar', 'Hogar y Limpieza Demo', 'Paquete', 2.95, 2.23, 5),
        ('MM-066', 'Toallas de papel 2 rollos', 'Limpieza del hogar', 'Hogar y Limpieza Demo', 'Paquete', 2.45, 1.86, 0),
        ('MM-067', 'Champú familiar 400 ml', 'Cuidado personal', 'Hogar y Limpieza Demo', 'Botella', 4.20, 3.23, 21),
        ('MM-068', 'Acondicionador 400 ml', 'Cuidado personal', 'Hogar y Limpieza Demo', 'Botella', 4.15, 3.20, 17),
        ('MM-069', 'Jabón de baño 120 g', 'Cuidado personal', 'Hogar y Limpieza Demo', 'Barra', 0.90, 0.65, 35),
        ('MM-070', 'Pasta dental 90 g', 'Cuidado personal', 'Hogar y Limpieza Demo', 'Tubo', 2.15, 1.62, 27),
        ('MM-071', 'Cepillo dental suave', 'Cuidado personal', 'Hogar y Limpieza Demo', 'Unidad', 1.65, 1.21, 18),
        ('MM-072', 'Desodorante roll-on 50 ml', 'Cuidado personal', 'Hogar y Limpieza Demo', 'Unidad', 3.40, 2.63, 13),
        ('MM-073', 'Pañales talla M 10 unidades', 'Cuidado personal', 'Hogar y Limpieza Demo', 'Paquete', 4.90, 3.77, 8),
        ('MM-074', 'Toallas sanitarias 10 unidades', 'Cuidado personal', 'Hogar y Limpieza Demo', 'Paquete', 2.30, 1.74, 4),
        ('MM-075', 'Alimento para perro adulto 1 kg', 'Mascotas', 'Hogar y Limpieza Demo', 'Funda', 3.65, 2.82, 21),
        ('MM-076', 'Alimento para gato adulto 500 g', 'Mascotas', 'Hogar y Limpieza Demo', 'Funda', 2.75, 2.13, 19),
        ('MM-077', 'Arena para gato 2 kg', 'Mascotas', 'Hogar y Limpieza Demo', 'Funda', 4.80, 3.71, 12),
        ('MM-078', 'Banano 1 kg empacado', 'Frutas y verduras', 'Frescos del Barrio Demo', 'Paquete', 1.15, 0.81, 24),
        ('MM-079', 'Tomate riñón 1 kg empacado', 'Frutas y verduras', 'Frescos del Barrio Demo', 'Paquete', 1.85, 1.37, 9),
        ('MM-080', 'Papa chola 1 kg empacada', 'Frutas y verduras', 'Frescos del Barrio Demo', 'Paquete', 1.35, 0.98, 0);

    IF (SELECT count(*) FROM traceflow_demo_catalog) <> 80 THEN
        RAISE EXCEPTION 'El catálogo de demostración debe contener exactamente 80 productos.';
    END IF;
    IF EXISTS (
        SELECT 1 FROM traceflow_demo_catalog
        WHERE sale_price <= 0 OR cost_price < 0 OR cost_price >= sale_price OR stock < 0
    ) THEN
        RAISE EXCEPTION 'Hay precios, costos o existencias inválidos en el catálogo demo.';
    END IF;
    IF EXISTS (
        SELECT 1 FROM traceflow_demo_catalog d
        WHERE NOT EXISTS (
            SELECT 1 FROM public.product_categories c
            WHERE c.company_id = v_company_id AND c.name = d.category_name
        ) OR NOT EXISTS (
            SELECT 1 FROM public.suppliers s
            WHERE s.company_id = v_company_id AND s.name = d.supplier_name
        )
    ) THEN
        RAISE EXCEPTION 'Hay categorías o proveedores sin correspondencia.';
    END IF;

    INSERT INTO public.products
        (id, company_id, category_id, supplier_id, sku, name, allow_fractional, unit,
         sale_price, cost_price, minimum_stock, is_active)
    SELECT gen_random_uuid(), v_company_id, c.id, s.id, d.sku, d.name, false, d.unit,
           d.sale_price, d.cost_price, 10.000, true
    FROM traceflow_demo_catalog d
    JOIN public.product_categories c
      ON c.company_id = v_company_id AND c.name = d.category_name
    JOIN public.suppliers s
      ON s.company_id = v_company_id AND s.name = d.supplier_name;

    INSERT INTO public.inventory_positions
        (company_id, branch_id, product_id, minimum_stock, average_cost)
    SELECT v_company_id, v_branch_id, p.id, NULL,
           CASE WHEN d.stock > 0 THEN d.cost_price ELSE NULL END
    FROM traceflow_demo_catalog d
    JOIN public.products p ON p.company_id = v_company_id AND p.sku = d.sku;

    INSERT INTO public.inventory_movements
        (id, company_id, branch_id, product_id, user_id, movement_type, quantity_delta,
         unit_cost, reason, source_type, source_id)
    SELECT gen_random_uuid(), v_company_id, v_branch_id, p.id, v_user_id, 'entry',
           d.stock, d.cost_price, 'Carga inicial de inventario de demostración',
           'demo_seed', v_company_id
    FROM traceflow_demo_catalog d
    JOIN public.products p ON p.company_id = v_company_id AND p.sku = d.sku
    WHERE d.stock > 0;

    RAISE NOTICE 'Cargados: 1 empresa, 1 sucursal, 3 propietarios, 5 proveedores, 20 clientes, 80 productos.';
END
$seed$;

COMMIT;
