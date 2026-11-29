# Diseño — VITA MANAGER

> **Diseño del sistema de escritorio legado.** Se conserva como referencia; no describe la arquitectura implementada en la plataforma web.

**Proyecto:** VITA MANAGER - Sistema de Gestión  
**Versión:** 1.0  
**Rol:** Arquitectura de Software

Este documento describe la **arquitectura de la aplicación**, el **diseño de la base de datos** y los **diagramas** (Entidad-Relación y Clases) en formato Mermaid.

---

## 1. Arquitectura de la aplicación

### 1.1 Patrón arquitectónico

La aplicación sigue una **arquitectura en capas** con separación clara de responsabilidades. La capa de presentación combina **Vista** y **Controlador** en las mismas clases (formularios Tkinter que reaccionan a eventos y delegan en el modelo), por lo que el estilo puede describirse como **MVC simplificado** o **Modelo–Vista (MV)** con controlador embebido en la vista.

- **Modelo:** clases en `Modulo/` que encapsulan lógica de negocio y acceso a datos (SQL vía `ConexionDB`).
- **Vista:** clases en `Formularios/` que dibujan la interfaz (Tkinter) y capturan la entrada del usuario.
- **Controlador:** no existe una capa explícita; cada vista decide qué método del modelo invocar ante cada evento (clic, Enter, etc.) y actualiza la pantalla según el resultado.

Las dependencias van en una sola dirección: **Presentación → Lógica de negocio → Acceso a datos → Base de datos**. No hay ciclos ni dependencias inversas.

### 1.2 Capas y responsabilidades

| Capa | Ubicación física | Responsabilidad |
|------|------------------|-----------------|
| **Presentación** | `Formularios/` | Interfaz gráfica (Tkinter), validación básica de entrada, delegación al modelo y actualización de widgets (tablas, mensajes). No contiene SQL ni reglas de negocio complejas. |
| **Lógica de negocio** | `Modulo/` | Reglas de dominio (validaciones, permisos por rol), orquestación de operaciones (ej. crear factura y líneas de venta, devolver stock al anular). Expone métodos que las vistas invocan. Ejecuta SQL usando la capa de acceso a datos. |
| **Acceso a datos** | `Conexion/` y uso desde `Modulo/` | `ConexionDB` proporciona la conexión a PostgreSQL. Las sentencias SQL están en los módulos de negocio (no hay una capa DAO separada); cada operación abre conexión, ejecuta, hace commit/rollback y cierra. |
| **Datos** | PostgreSQL + scripts en `sql/` | Persistencia. Esquema versionado mediante scripts SQL (creación de tablas y migraciones). |
| **Utilidades** | `Util/` | Código transversal: paleta de colores (`paleta.py`), helpers de UI (`generico.py`), configuración de aplicación (`config_app.py`), validaciones reutilizables (`Validaciones.py`). |

### 1.3 Flujo de una operación típica

```
Usuario (clic/tecla)
    → Vista (Formularios): lee widgets, valida entrada
    → Modelo (Modulo): reglas de negocio, ConexionDB.obtener_conexion()
    → PostgreSQL: SELECT / INSERT / UPDATE / DELETE
    → Modelo: commit/rollback, retorna resultado
    → Vista: messagebox, actualiza tabla/listado
```

**Ejemplo (guardar cliente):**  
El usuario rellena Cédula, Nombres, Apellidos en `ClientesView` y pulsa guardar. La vista llama a `self.modelo.nuevo_cliente(...)`. La clase `Clientes` obtiene una conexión, ejecuta `INSERT INTO clientes ...`, hace commit y devuelve `True`. La vista muestra «Cliente guardado» y llama a `cargar_todos()` para refrescar la tabla.

### 1.4 Punto de entrada y contenedor principal

- **main.py:** instancia `FormLoginDesigner()` y arranca el bucle principal de Tkinter.
- **FormLoginDesigner** (formulario_login.py): ventana de login; al validar con `Login(usuario, password).validar()` abre `MainMenu` y pasa `nombres`, `apellidos`, `rol` y `usuario_id`.
- **MainMenu** (Menu_principal.py): ventana principal (Toplevel) con barra superior (usuario, rol, Cerrar sesión), sidebar con opciones según rol (Inicio, Usuarios, Clientes, Productos, Ventas, Facturas, Reportes, Inventario, Config.) y área de contenido donde se cargan dinámicamente las vistas (ClientesView, VentasView, etc.) según la opción elegida.

### 1.5 Control de acceso

- **MainMenu** mantiene un diccionario `permisos` por rol (administrador, vendedor, bodega) y solo muestra en el sidebar las opciones permitidas.
- Las vistas refuerzan las acciones sensibles (ej. eliminar cliente, anular factura) comprobando el rol antes de llamar al modelo; si no corresponde, muestran un mensaje de permiso denegado.

---

## 2. Diseño de la base de datos

La base de datos es **PostgreSQL**. **Esquema exclusivo: `vita_manager_bd`**. Las tablas se crean en singular (usuario, cliente, producto, factura, venta) con `sql/01_crear_tablas.sql` y se amplían con migraciones. A continuación se describen las tablas del esquema resultante.

### 2.1 Tabla: usuarios

Usuarios del sistema (login y gestión por rol).

| Campo    | Tipo         | Restricciones     | Descripción |
|----------|--------------|-------------------|-------------|
| id       | SERIAL       | PRIMARY KEY       | Identificador único autogenerado. |
| username | VARCHAR(50)  | UNIQUE NOT NULL   | Nombre de usuario para login. |
| password | VARCHAR(100) | NOT NULL          | Contraseña (en la implementación actual en texto plano). |
| rol      | VARCHAR(30)  | NOT NULL          | Rol: Administrador, Vendedor, Bodega (o variantes). |
| nombres  | VARCHAR(100) | NOT NULL          | Nombres del usuario. |
| apellidos| VARCHAR(100) | NULL              | Apellidos del usuario. |

**Índices:** `idx_usuarios_username` sobre `username`.

---

### 2.2 Tabla: clientes

Datos de clientes (personas o entidades que compran).

| Campo     | Tipo          | Restricciones | Descripción |
|-----------|---------------|---------------|-------------|
| id        | SERIAL        | PRIMARY KEY   | Identificador único autogenerado. |
| cedula    | VARCHAR(20)   | NOT NULL      | Cédula o documento de identidad. |
| nombres   | VARCHAR(100)  | NOT NULL      | Nombres del cliente. |
| apellidos | VARCHAR(100)  | NULL          | Apellidos del cliente. |
| telefono  | VARCHAR(30)   | NULL          | Teléfono de contacto (añadido por migración). |
| direccion | VARCHAR(250)  | NULL          | Dirección (añadida por migración). |

**Índices:** `idx_clientes_cedula` sobre `cedula`.

---

### 2.3 Tabla: productos

Catálogo de productos (marca, stock y precio).

| Campo | Tipo          | Restricciones     | Descripción |
|-------|---------------|-------------------|-------------|
| id    | SERIAL        | PRIMARY KEY       | Identificador único autogenerado. |
| marca | VARCHAR(150)  | NOT NULL          | Nombre/descripción del producto. |
| stock | INTEGER       | NOT NULL DEFAULT 0| Cantidad en inventario. |
| precio| DECIMAL(12,2) | NOT NULL          | Precio unitario. |

**Índices:** `idx_productos_marca` sobre `marca`.

---

### 2.4 Tabla: facturas

Cabecera del pedido/factura (código único, cliente, total, estado, método de pago, vendedor opcional).

| Campo             | Tipo          | Restricciones              | Descripción |
|-------------------|---------------|----------------------------|-------------|
| id                | SERIAL        | PRIMARY KEY                | Identificador único autogenerado. |
| codigo            | VARCHAR(20)   | UNIQUE NOT NULL            | Código único tipo FAC-AAAA-NNNN. |
| cliente_id        | INTEGER       | NOT NULL, FK → clientes(id)| Cliente al que se factura. |
| fecha             | TIMESTAMP     | DEFAULT CURRENT_TIMESTAMP  | Fecha y hora de creación. |
| total             | DECIMAL(12,2) | NOT NULL                   | Total de la factura. |
| estado            | VARCHAR(20)   | DEFAULT 'pendiente_pago'   | pendiente_pago, pagado, anulada. |
| metodo_pago       | VARCHAR(50)   | NULL                       | Efectivo, Transferencia, Tarjeta, etc. |
| observaciones     | TEXT          | NULL                       | Notas adicionales. |
| comprobante_ruta  | VARCHAR(500)  | NULL                       | Ruta del comprobante/voucher (migración). |
| vendedor_id       | INTEGER       | NULL, FK → usuarios(id)    | Usuario que atendió la venta (migración). |

**Índices:** `idx_facturas_cliente_id`, `idx_facturas_estado`, `idx_facturas_codigo`, `idx_facturas_vendedor_id`.

---

### 2.5 Tabla: ventas

Detalle de ventas (líneas de pedido); cada fila es un producto vendido, opcionalmente asociado a una factura.

| Campo      | Tipo          | Restricciones               | Descripción |
|------------|---------------|-----------------------------|-------------|
| id         | SERIAL        | PRIMARY KEY                 | Identificador único autogenerado. |
| cliente_id | INTEGER       | NOT NULL, FK → clientes(id) | Cliente de la venta. |
| producto_id| INTEGER       | NOT NULL, FK → productos(id)| Producto vendido. |
| cantidad   | INTEGER       | NOT NULL                    | Unidades vendidas. |
| total      | DECIMAL(12,2) | NOT NULL                    | Subtotal (precio × cantidad en el momento de la venta). |
| fecha      | TIMESTAMP     | DEFAULT CURRENT_TIMESTAMP   | Fecha y hora del registro. |
| factura_id | INTEGER       | NULL, FK → facturas(id)     | Factura a la que pertenece esta línea (NULL si venta sin factura). |

**Índices:** `idx_ventas_cliente_id`, `idx_ventas_producto_id`, `idx_ventas_factura_id`, `idx_ventas_fecha`.

---

### 2.6 Resumen de relaciones

- **usuarios** 1 — * **facturas** (vendedor_id): un usuario puede ser vendedor de muchas facturas.
- **clientes** 1 — * **facturas** (cliente_id): un cliente tiene muchas facturas.
- **clientes** 1 — * **ventas** (cliente_id): un cliente tiene muchas líneas de venta.
- **productos** 1 — * **ventas** (producto_id): un producto aparece en muchas líneas de venta.
- **facturas** 1 — * **ventas** (factura_id): una factura tiene muchas líneas de venta.

---

## 3. Diagrama Entidad-Relación (Mermaid)

El siguiente código Mermaid define el **modelo Entidad-Relación** de la base de datos (tablas, atributos y relaciones). Puedes copiarlo en [mermaid.live](https://mermaid.live) o en cualquier visor que soporte Mermaid.

```mermaid
erDiagram
    usuarios {
        int id PK
        varchar username UK "UNIQUE NOT NULL"
        varchar password "NOT NULL"
        varchar rol "NOT NULL"
        varchar nombres "NOT NULL"
        varchar apellidos "NULL"
    }

    clientes {
        int id PK
        varchar cedula "NOT NULL"
        varchar nombres "NOT NULL"
        varchar apellidos "NULL"
        varchar telefono "NULL"
        varchar direccion "NULL"
    }

    productos {
        int id PK
        varchar marca "NOT NULL"
        int stock "NOT NULL DEFAULT 0"
        decimal precio "NOT NULL"
    }

    facturas {
        int id PK
        varchar codigo UK "UNIQUE NOT NULL"
        int cliente_id FK "NOT NULL"
        timestamp fecha "DEFAULT CURRENT_TIMESTAMP"
        decimal total "NOT NULL"
        varchar estado "DEFAULT pendiente_pago"
        varchar metodo_pago "NULL"
        text observaciones "NULL"
        varchar comprobante_ruta "NULL"
        int vendedor_id FK "NULL"
    }

    ventas {
        int id PK
        int cliente_id FK "NOT NULL"
        int producto_id FK "NOT NULL"
        int cantidad "NOT NULL"
        decimal total "NOT NULL"
        timestamp fecha "DEFAULT CURRENT_TIMESTAMP"
        int factura_id FK "NULL"
    }

    usuarios ||--o{ facturas : "vendedor_id"
    clientes ||--o{ facturas : "cliente_id"
    clientes ||--o{ ventas : "cliente_id"
    productos ||--o{ ventas : "producto_id"
    facturas ||--o{ ventas : "factura_id"
```

---

## 4. Diagrama de Clases (Mermaid)

El siguiente código Mermaid representa las **clases principales** del sistema (Conexión, Modelo y Presentación) y sus relaciones. Incluye la capa de infraestructura (`ConexionDB`), los módulos de negocio (`Login`, `Usuarios`, `Clientes`, `Productos`, `Ventas`, `Facturas`, `Reportes`, `Config`) y las vistas (`FormLoginDesigner`, `MainMenu`, `*View`).

```mermaid
classDiagram
    direction TB

    class ConexionDB {
        +obtener_conexion() Connection
    }

    class Login {
        -usuario: str
        -password: str
        +validar() dict
    }

    class Usuarios {
        -rol_actual: str
        +listar() list
        +nuevo_usuario(username, password, rol, nombres, apellidos) bool
        +actualizar(id_usuario, username, rol) bool
        +eliminar(id_usuario) void
        +cambiar_password(usuario_id, password_actual, password_nueva) bool
    }

    class Clientes {
        +listar() list
        +nuevo_cliente(cedula, nombres, apellidos, telefono, direccion) bool
        +actualizar(id_cliente, ...) bool
        +eliminar(id_cliente) void
        +buscar(termino) list
    }

    class Productos {
        +listar() list
        +guardar(marca, stock, precio) bool
        +actualizar(id_producto, marca, stock, precio) bool
        +eliminar(id_producto) bool
        +registrar_ingreso(producto_id, cantidad) bool
    }

    class Ventas {
        +obtener_cliente_por_codigo(codigo) tuple
        +stock_disponible(producto_id) int
        +registrar(cliente_id, producto_id, cantidad) float
        +listar() list
        +registrar_con_factura(cliente_id, lineas, vendedor_id) tuple
    }

    class Facturas {
        -_generar_codigo() str
        +crear(cliente_id, total, vendedor_id) tuple
        +marcar_pagada(factura_id, metodo_pago, comprobante_ruta) bool
        +anular(factura_id) bool
        +listar(filtro_estado) list
        +facturas_por_vendedor(vendedor_id) list
    }

    class Reportes {
        +estadisticas_dashboard() dict
        +ventas_por_fecha(fecha) list
        +productos_mas_vendidos() list
        +clientes_frecuentes() list
        +facturas_por_vendedor(vendedor_id) list
    }

    class Config {
        -archivo: str
        +cargar() dict
        +guardar(datos) bool
    }

    class FormLoginDesigner {
        -ventana: Tk
        -usuario_var: StringVar
        -password_var: StringVar
        -_configurar_ventana() void
        -_crear_widgets() void
        -_eventos() void
        -verificar() void
    }

    class MainMenu {
        -parent: Tk
        -usuario: str
        -rol: str
        -usuario_id: int
        -module_routes: dict
        -permisos: dict
        +show_view(nombre) void
        -_build_sidebar() void
        -_build_inicio() void
        -cerrar() void
    }

    class ClientesView {
        -modelo: Clientes
        -var_id: StringVar
        -var_cedula: StringVar
        -tree: Treeview
        +cargar_todos() void
        +actualizar() void
        +eliminar() void
    }

    class UsuariosView {
        -modelo: Usuarios
        -var_id: StringVar
        -var_usuario: StringVar
        -var_rol: StringVar
        -tree: Treeview
        +cargar_todos() void
        +actualizar_usuario() void
        +eliminar_usuario() void
    }

    class ProductosView {
        -modelo: Productos
        -tree: Treeview
        +cargar_todos() void
        +guardar() void
        +actualizar() void
        +eliminar() void
    }

    class VentasView {
        -modelo_ventas: Ventas
        -modelo_facturas: Facturas
        -modelo_clientes: Clientes
        -modelo_productos: Productos
        +_cargar_cliente() void
        +_agregar_al_pedido() void
        +generar_factura() void
    }

    class FacturasView {
        -modelo_facturas: Facturas
        -modelo_ventas: Ventas
        -tree: Treeview
        +_cargar_lista() void
        +_ver_detalle() void
        +marcar_pagada() void
    }

    class InventarioView {
        -modelo: Productos
        +cargar_inventario() void
        +registrar_ingreso() void
    }

    class ReportesView {
        -modelo_reportes: Reportes
        +_gen_ventas() void
        +_gen_productos() void
        +_gen_mis_ventas() void
    }

    class ConfigView {
        -var_umbral: StringVar
        -_guardar_umbral() void
        -_cambiar_password() void
        -_exportar_respaldo() void
    }

    Login --> ConexionDB : usa
    Usuarios --> ConexionDB : usa
    Clientes --> ConexionDB : usa
    Productos --> ConexionDB : usa
    Ventas --> ConexionDB : usa
    Facturas --> ConexionDB : usa
    Reportes --> ConexionDB : usa

    FormLoginDesigner --> Login : usa
    FormLoginDesigner ..> MainMenu : crea
    MainMenu *-- ClientesView : contiene
    MainMenu *-- UsuariosView : contiene
    MainMenu *-- ProductosView : contiene
    MainMenu *-- VentasView : contiene
    MainMenu *-- FacturasView : contiene
    MainMenu *-- InventarioView : contiene
    MainMenu *-- ReportesView : contiene
    MainMenu *-- ConfigView : contiene

    ClientesView --> Clientes : modelo
    UsuariosView --> Usuarios : modelo
    ProductosView --> Productos : modelo
    VentasView --> Ventas : usa
    VentasView --> Facturas : usa
    VentasView --> Clientes : usa
    VentasView --> Productos : usa
    FacturasView --> Facturas : modelo
    FacturasView --> Ventas : usa
    InventarioView --> Productos : modelo
    ReportesView --> Reportes : modelo
    ConfigView ..> Usuarios : cambiar_password
```

---

## 5. Resumen

| Aspecto | Decisión |
|--------|----------|
| **Arquitectura** | Capas (Presentación → Lógica de negocio → Acceso a datos → BD) con MVC simplificado (Vista + Controlador en formularios). |
| **Base de datos** | PostgreSQL; 5 tablas: usuarios, clientes, productos, facturas, ventas; esquema versionado con scripts y migraciones. |
| **Diagramas** | ER y de Clases en Mermaid; integrados en este documento y disponibles en `docs/diagramas/` como archivos `.mmd`. |

Este diseño permite mantener responsabilidades claras, dependencias unidireccionales y un esquema de datos documentado y trazable con el código.
