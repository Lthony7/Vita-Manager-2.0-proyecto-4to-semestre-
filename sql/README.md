# Scripts SQL - VITA MANAGER

## Esquema de datos: vita_manager_bd

Todas las tablas del sistema residen exclusivamente en el esquema **`vita_manager_bd`**. Los scripts crean el esquema si no existe y establecen `search_path` automáticamente. La aplicación conecta con `options="-c search_path=vita_manager_bd"` (ver `Conexion/conexion_bd.py`).

## Configuración rápida (todo en uno)

Ejecute el script de configuración completa desde la carpeta `sql/`:

```batch
setup_completo.bat
```

Crea la base de datos, tablas, migraciones e inserta los usuarios del sistema:
- **Administrador 1:** Admin / 12345
- **Administrador 2:** Admin2 / 123456
- **Vendedor 1:** ana.martinez / vend2024
- **Vendedor 2:** pedro.gomez / ventas01
- **Bodeguero:** roberto.vega / bodega24

## Orden de ejecución manual

### Base de datos nueva (desde cero)

1. Crear la base de datos en PostgreSQL:
   ```sql
   CREATE DATABASE vita_manager;
   \c vita_manager
   ```

2. Ejecutar el script de tablas:
   ```bash
   psql -U postgres -d vita_manager -f sql/01_crear_tablas.sql
   ```
   O desde `psql` conectado a `vita_manager`:
   ```sql
   \i sql/01_crear_tablas.sql
   ```

### Base de datos que ya tiene cliente, producto y venta (sin factura)

Solo ejecutar la migración de facturas:

```bash
psql -U postgres -d vita_manager -f sql/migracion_facturas.sql
```

### Añadir comprobante de pago / voucher y soporte para factura anulada

Si ya tienes la tabla `factura` y quieres guardar la ruta del comprobante (transferencia) o voucher (tarjeta):

```bash
psql -U postgres -d vita_manager -f sql/migracion_comprobantes_anulada.sql
```

### Añadir teléfono y dirección a clientes

Para datos completos de clientes (teléfono, dirección):

```bash
psql -U postgres -d vita_manager -f sql/migracion_clientes_telefono_direccion.sql
```

### Usuarios del sistema

- **Usuarios de producción** (05_usuarios_sistema.sql): 2 administradores, 2 vendedores, 1 bodeguero.
  ```bash
  psql -U postgres -d vita_manager -f sql/05_usuarios_sistema.sql
  ```
- **Usuarios demo alternativos** (04_datos_demo_usuarios.sql): admin, vendedor, bodega (solo para pruebas).
- **50 productos lácteos** (nombres y precios orientativos Ecuador):
  ```bash
  psql -U postgres -d vita_manager -f sql/02_datos_demo_productos.sql
  ```
- **30 clientes ficticios** (Santa Elena): ejecutar **después** de `migracion_clientes_telefono_direccion.sql`:
  ```bash
  psql -U postgres -d vita_manager -f sql/03_datos_demo_clientes.sql
  ```

---

## Tablas creadas por `01_crear_tablas.sql` (esquema vita_manager_bd)

| Tabla   | Descripción                                      |
|---------|--------------------------------------------------|
| usuario | Login y roles (Administrador, Vendedor, Bodega) |
| cliente | Cédula, nombres, apellidos (+ telefono, direccion si se ejecuta la migración) |
| producto | Marca, stock, precio                            |
| factura | Cabecera de pedido (código FAC-AAAA-NNNN, total, estado, método pago) |
| venta   | Detalle de ventas (cliente, producto, cantidad, total, fecha, factura_id) |

---

## Nota

- La contraseña de usuarios debe guardarse de forma segura (en producción usar hash, ej. bcrypt).
- Ajusta `Conexion/conexion_bd.py` (host, user, password, database) según tu entorno.
- Las tablas se crean únicamente en `vita_manager_bd`; los respaldos (pg_dump) incluyen solo ese esquema.
