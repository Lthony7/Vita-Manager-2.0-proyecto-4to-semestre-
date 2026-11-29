# Scripts exactos usados en el proyecto VITA MANAGER

Estos son los scripts SQL que se usan en el proyecto. **No se ejecutan desde Python**: se ejecutan manualmente con `psql` (o pgAdmin/DBeaver) según el README en `sql/README.md`.

**Esquema exclusivo: `vita_manager_bd`** — Todas las tablas residen en `vita_manager_bd` (tablas en singular: usuario, cliente, producto, factura, venta, etc.). Ver `sql/01_crear_tablas.sql` y `sql/README.md` para los scripts actuales.

---

## Orden de ejecución recomendado

| Orden | Archivo | Cuándo usarlo |
|-------|---------|----------------|
| 1 | `01_crear_tablas.sql` | Base de datos nueva (crear tablas) |
| 2 | `migracion_clientes_telefono_direccion.sql` | Añadir teléfono y dirección a clientes |
| 3 | `migracion_facturas.sql` | Si ya tenías ventas sin facturas |
| 4 | `migracion_comprobantes_anulada.sql` | Comprobante/voucher y factura anulada |
| 5 | `migracion_vendedor_facturas.sql` | Vendedor en facturas |
| (opcional) | `04_datos_demo_usuarios.sql` | Usuarios iniciales (admin, vendedor, bodega) |
| (opcional) | `02_datos_demo_productos.sql` | 50 productos demo |
| (opcional) | `03_datos_demo_clientes.sql` | 30 clientes demo (requiere migración clientes) |

---

## 1. `sql/01_crear_tablas.sql`

```sql
-- ============================================================
-- VITA MANAGER - Script de creación de tablas (PostgreSQL)
-- Ejecutar en una base de datos vacía (ej: vita_manager).
-- Orden: crear BD con CREATE DATABASE vita_manager; luego \i sql/01_crear_tablas.sql
-- ============================================================

-- 1) Usuarios (login y gestión de usuarios)
CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    rol VARCHAR(30) NOT NULL,
    nombres VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100)
);

CREATE INDEX IF NOT EXISTS idx_usuarios_username ON usuarios(username);

-- 2) Clientes
CREATE TABLE IF NOT EXISTS clientes (
    id SERIAL PRIMARY KEY,
    cedula VARCHAR(20) NOT NULL,
    nombres VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100)
);

CREATE INDEX IF NOT EXISTS idx_clientes_cedula ON clientes(cedula);

-- 3) Productos
CREATE TABLE IF NOT EXISTS productos (
    id SERIAL PRIMARY KEY,
    marca VARCHAR(150) NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0,
    precio DECIMAL(12, 2) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_productos_marca ON productos(marca);

-- 4) Facturas (cabecera de pedido / código de pago)
CREATE TABLE IF NOT EXISTS facturas (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(20) UNIQUE NOT NULL,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id_cliente),
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total DECIMAL(12, 2) NOT NULL,
    estado VARCHAR(20) DEFAULT 'pendiente_pago',
    metodo_pago VARCHAR(50) NULL,
    observaciones TEXT NULL
);

CREATE INDEX IF NOT EXISTS idx_facturas_cliente_id ON facturas(cliente_id);
CREATE INDEX IF NOT EXISTS idx_facturas_estado ON facturas(estado);
CREATE INDEX IF NOT EXISTS idx_facturas_codigo ON facturas(codigo);

-- 5) Ventas (detalle de ventas; puede vincularse a una factura)
CREATE TABLE IF NOT EXISTS ventas (
    id SERIAL PRIMARY KEY,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id_cliente),
    producto_id INTEGER NOT NULL REFERENCES productos(id_producto),
    cantidad INTEGER NOT NULL,
    total DECIMAL(12, 2) NOT NULL,
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    factura_id INTEGER NULL REFERENCES facturas(id_factura)
);

CREATE INDEX IF NOT EXISTS idx_ventas_cliente_id ON ventas(cliente_id);
CREATE INDEX IF NOT EXISTS idx_ventas_producto_id ON ventas(producto_id);
CREATE INDEX IF NOT EXISTS idx_ventas_factura_id ON ventas(factura_id);
CREATE INDEX IF NOT EXISTS idx_ventas_fecha ON ventas(fecha);
```

---

## 2. `sql/migracion_clientes_telefono_direccion.sql`

```sql
-- Añadir teléfono y dirección a clientes (para datos completos de demostración)
-- Ejecutar: \i sql/migracion_clientes_telefono_direccion.sql

ALTER TABLE clientes
  ADD COLUMN IF NOT EXISTS telefono VARCHAR(30),
  ADD COLUMN IF NOT EXISTS direccion VARCHAR(250);

COMMENT ON COLUMN clientes.telefono IS 'Teléfono de contacto';
COMMENT ON COLUMN clientes.direccion IS 'Dirección (ej. Santa Elena)';
```

---

## 3. `sql/migracion_facturas.sql`

```sql
-- Migración: Facturación escalable
-- Ejecutar UNA VEZ en la base de datos vita_manager (PostgreSQL).
-- Desde psql: \i sql/migracion_facturas.sql
-- O desde pgAdmin / DBeaver: ejecutar este archivo.

-- Tabla de facturas (cabecera del pedido)
CREATE TABLE IF NOT EXISTS facturas (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(20) UNIQUE NOT NULL,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id_cliente),
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total DECIMAL(12, 2) NOT NULL,
    estado VARCHAR(20) DEFAULT 'pendiente_pago',
    metodo_pago VARCHAR(50) NULL,
    observaciones TEXT NULL
);

-- Vincular ventas a factura (permite NULL para ventas antiguas)
ALTER TABLE ventas ADD COLUMN IF NOT EXISTS factura_id INTEGER REFERENCES facturas(id_factura);

-- Índices para consultas
CREATE INDEX IF NOT EXISTS idx_ventas_factura_id ON ventas(factura_id);
CREATE INDEX IF NOT EXISTS idx_facturas_cliente_id ON facturas(cliente_id);
CREATE INDEX IF NOT EXISTS idx_facturas_estado ON facturas(estado);
```

---

## 4. `sql/migracion_comprobantes_anulada.sql`

```sql
-- Migración: Comprobante de pago/voucher y soporte para factura anulada
-- Ejecutar UNA VEZ después de migracion_facturas.sql

-- Columna para guardar ruta del comprobante (transferencia) o voucher (tarjeta)
ALTER TABLE facturas ADD COLUMN IF NOT EXISTS comprobante_ruta VARCHAR(500) NULL;

-- El estado 'anulada' ya es válido (VARCHAR(20)); no requiere cambio de esquema.
-- Comentario: las facturas eliminadas por el administrador pasan a estado 'anulada'.
```

---

## 5. `sql/migracion_vendedor_facturas.sql`

```sql
-- Añadir vendedor a facturas (para comisión y evidencia en factura)
-- Ejecutar UNA VEZ en la base de datos vita_manager.

ALTER TABLE facturas ADD COLUMN IF NOT EXISTS vendedor_id INTEGER REFERENCES usuarios(id_usuario);
CREATE INDEX IF NOT EXISTS idx_facturas_vendedor_id ON facturas(vendedor_id);
```

---

## 6. `sql/04_datos_demo_usuarios.sql`

```sql
-- ============================================================
-- VITA MANAGER - Datos de demostración: usuarios iniciales
-- Ejecutar después de 01_crear_tablas.sql
-- Contraseñas en texto plano solo para demo; en producción usar hash (ej. bcrypt).
-- ============================================================

INSERT INTO usuarios (username, password, rol, nombres, apellidos) VALUES
('admin', 'admin', 'Administrador', 'Samuel', 'Espinel'),
('vendedor', 'vendedor', 'Vendedor', 'María', 'Vendedora'),
('bodega', 'bodega', 'Bodega', 'Carlos', 'Bodega');
```

---

## 7. `sql/02_datos_demo_productos.sql`

```sql
-- ============================================================
-- VITA MANAGER - Datos de demostración: 50 productos lácteos
-- Nombres y precios orientativos (Ecuador, USD). Ejecutar después de 01_crear_tablas.sql
-- ============================================================

INSERT INTO productos (marca, stock, precio) VALUES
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
('Yogurt natural entero 1L', 65, 1.65),
('Yogurt natural light 1L', 58, 1.72),
('Yogurt sabor fresa 1L', 72, 1.80),
('Yogurt sabor durazno 1L', 68, 1.80),
('Yogurt sabor mora 900g', 62, 1.75),
('Yogurt griego natural 170g', 88, 0.95),
('Yogurt bebible sabor frutas 200ml', 150, 0.55),
('Yogurt con cereal 150g', 90, 0.85),
('Yogurt sin lactosa 1L', 45, 2.15),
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
('Crema de leche 200ml', 80, 1.45),
('Crema de leche 500ml', 45, 3.20),
('Crema chantilly 250g', 40, 2.95),
('Mantequilla con sal 200g', 90, 2.35),
('Mantequilla sin sal 200g', 75, 2.50),
('Mantequilla light 200g', 65, 2.65),
('Margarina 500g', 85, 2.10),
('Dulce de leche 400g', 70, 2.40),
('Flan de vainilla 90g', 120, 0.75),
('Flan de caramelo 90g', 115, 0.75),
('Arroz con leche 200g', 95, 1.05),
('Natilla 200g', 88, 1.35),
('Manjar blanco 350g', 62, 2.55),
('Requesón 250g', 50, 1.95),
('Cuajada 300g', 55, 2.15),
('Kumis natural 1L', 42, 1.85),
('Kefir natural 500ml', 38, 2.25),
('Leche de almendras 1L', 44, 2.95),
('Leche de soya 1L', 52, 1.75);
```

---

## 7. `sql/03_datos_demo_clientes.sql`

```sql
-- ============================================================
-- VITA MANAGER - Datos de demostración: 30 clientes ficticios
-- Provincia de Santa Elena (Ecuador). Ejecutar después de migracion_clientes_telefono_direccion.sql
-- ============================================================

INSERT INTO clientes (cedula, nombres, apellidos, telefono, direccion) VALUES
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
```

---

## Cómo ejecutarlos

Desde la raíz del proyecto, con PostgreSQL y `psql`:

```bash
# Crear BD (una vez)
psql -U postgres -c "CREATE DATABASE vita_manager;"

# Tablas base
psql -U postgres -d vita_manager -f sql/01_crear_tablas.sql

# Migraciones (según necesites)
psql -U postgres -d vita_manager -f sql/migracion_clientes_telefono_direccion.sql
psql -U postgres -d vita_manager -f sql/migracion_facturas.sql
psql -U postgres -d vita_manager -f sql/migracion_comprobantes_anulada.sql
psql -U postgres -d vita_manager -f sql/migracion_vendedor_facturas.sql

# Datos demo (opcional)
psql -U postgres -d vita_manager -f sql/04_datos_demo_usuarios.sql
psql -U postgres -d vita_manager -f sql/02_datos_demo_productos.sql
psql -U postgres -d vita_manager -f sql/03_datos_demo_clientes.sql
```

La aplicación Python usa **psycopg2** y consultas embebidas en los módulos (`Modulo/Clientes.py`, `Modulo/Productos.py`, `Modulo/Facturas.py`, etc.); no ejecuta estos archivos `.sql` automáticamente.
