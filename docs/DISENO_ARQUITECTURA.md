# Diseño de Arquitectura - VITA MANAGER

> **Diseño de la versión de escritorio legado.** La arquitectura objetivo vigente está en [docs/04_ARQUITECTURA/ARQUITECTURA.md](04_ARQUITECTURA/ARQUITECTURA.md).

**Proyecto:** VITA MANAGER - Sistema de Gestión  
**Versión:** 1.0  
**Fecha:** Febrero 2026

---

## 1. Estructura de archivos del proyecto

```
Proyecto_Vita_Manager/
├── main.py                 # Punto de entrada: lanza FormLoginDesigner
├── requirements.txt        # Dependencias Python (psycopg2, Pillow, reportlab, matplotlib)
├── config.json             # Configuración de aplicación (umbral stock bajo, etc.)
│
├── Conexion/               # Capa de acceso a datos (infraestructura)
│   └── conexion_bd.py      # ConexionDB: conexión PostgreSQL
│
├── Modulo/                 # Capa de lógica de negocio (modelo de dominio + servicios)
│   ├── Login.py            # Login: validación de credenciales
│   ├── Usuarios.py         # Usuarios: CRUD y roles
│   ├── Clientes.py         # Clientes: CRUD y búsqueda
│   ├── Productos.py        # Productos: CRUD, stock
│   ├── Ventas.py           # Ventas: registro, facturación, detalle
│   ├── Facturas.py         # Facturas: cabecera, código, estados, vendedor
│   ├── Reportes.py         # Reportes: estadísticas, consultas agregadas
│   └── Config.py           # Config: carga/guardado JSON (legacy/alternativo)
│
├── Formularios/            # Capa de presentación (vistas y controlador implícito)
│   ├── formulario_login.py # FormLoginDesigner: ventana de login
│   ├── Menu_principal.py   # MainMenu: contenedor, sidebar, rutas por rol
│   ├── formulario_clientes.py   # ClientesView
│   ├── formulario_productos.py   # ProductosView
│   ├── formulario_usuarios.py    # UsuariosView
│   ├── formulario_ventas.py     # VentasView
│   ├── formulario_facturas.py   # FacturasView
│   ├── formulario_inventario.py # InventarioView
│   ├── formulario_reportes.py   # ReportesView
│   └── formulario_config.py     # ConfigView
│
├── Util/                   # Utilidades transversales
│   ├── paleta.py           # PALETA_VITA: colores de la interfaz
│   ├── generico.py         # leer_imagen, centrar_ventana, etc.
│   ├── config_app.py       # cargar/guardar config.json, umbral stock
│   └── Validaciones.py     # Reglas de validación reutilizables
│
├── sql/                    # Esquema y datos de la base de datos
│   ├── 01_crear_tablas.sql
│   ├── migracion_*.sql
│   ├── 02_datos_demo_productos.sql
│   ├── 03_datos_demo_clientes.sql
│   └── 04_datos_demo_usuarios.sql
│
├── Imagenes/               # Recursos estáticos
│   ├── logo.png
│   └── icono_vita.png
│
└── docs/                   # Documentación
    ├── DISENO_ARQUITECTURA.md
    ├── SRS_VITA_MANAGER_ISO29148.md
    └── diagramas/           # Diagramas Mermaid
```

---

## 2. Patrón arquitectónico: Capas (con rasgos MVC)

El sistema sigue una **arquitectura en capas** con separación clara entre presentación, lógica de negocio y acceso a datos. La presentación combina **Vista** y **Controlador** en las mismas clases (formularios Tkinter que reaccionan a eventos y llaman al modelo), por lo que puede describirse como **MVC simplificado** o **Modelo–Vista (MV)** con controlador embebido en la vista.

### 2.1 Capas

| Capa | Ubicación | Responsabilidad |
|------|-----------|-----------------|
| **Presentación** | `Formularios/` | Interfaz gráfica (Tkinter), captura de eventos, validación de entrada básica y delegación al módulo de negocio. No contiene SQL ni lógica de dominio compleja. |
| **Lógica de negocio** | `Modulo/` | Reglas de negocio, validaciones de rol, orquestación de operaciones (ej. crear factura + líneas de venta), y uso de la capa de acceso a datos. Expone métodos que las vistas invocan. |
| **Acceso a datos** | `Conexion/` + SQL en `Modulo/` | Establecimiento de conexión a PostgreSQL (`ConexionDB`). Las consultas e inserciones/actualizaciones están en los propios módulos de negocio (no en un DAO separado), usando `ConexionDB.obtener_conexion()`. |
| **Datos** | PostgreSQL + `sql/` | Persistencia. Esquema definido y versionado en scripts SQL. |
| **Utilidades** | `Util/` | Funciones y constantes compartidas: paleta de colores, carga de imágenes, configuración de aplicación (config.json), validaciones reutilizables. |

### 2.2 Flujo típico (ejemplo: guardar cliente)

1. **Vista** (`ClientesView`): El usuario pulsa “Guardar” → el formulario lee los campos y llama a `self.modelo.nuevo_cliente(cedula, nombres, ...)`.
2. **Modelo** (`Clientes`): Valida datos, obtiene conexión vía `ConexionDB.obtener_conexion()`, ejecuta `INSERT`, hace commit/rollback y devuelve éxito/fallo.
3. **Vista**: Muestra mensaje (messagebox) y actualiza la tabla (p. ej. `cargar_todos()` que llama a `self.modelo.listar()`).

No existe una capa “Controlador” explícita: la vista actúa como controlador (decide qué método del modelo llamar y cuándo).

### 2.3 Dependencias entre capas

- **Formularios** → **Modulo**: cada vista instancia uno o más módulos (Clientes, Productos, Ventas, Facturas, Reportes, Usuarios, etc.).
- **Formularios** → **Util**: paleta, generico (imágenes, centrado), config_app (umbral).
- **Modulo** → **Conexion**: todos los módulos que acceden a BD usan `ConexionDB.obtener_conexion()`.
- **Modulo** → **Util**: Reportes y otros pueden usar `config_app.get_umbral_stock_bajo()`.
- **Conexion** no depende de Modulo ni Formularios.
- **Util** no depende de Formularios ni Modulo (salvo imports opcionales).

No hay ciclo entre capas: la dependencia va siempre de presentación hacia abajo (negocio → datos/utilidades).

---

## 3. Elementos clave

### 3.1 Punto de entrada y ventanas

- **main.py**: Crea y arranca `FormLoginDesigner()` (ventana de login).
- **FormLoginDesigner**: Tras login exitoso, instancia `MainMenu` (Toplevel) y pasa rol, nombres, apellidos y usuario_id. Oculta o cierra la ventana de login.
- **MainMenu**: Contenedor con sidebar (opciones según rol), área de contenido y carga dinámica de vistas (`ProductosView`, `ClientesView`, etc.) según la opción elegida.

### 3.2 Control de acceso

- **MainMenu** define `permisos` por rol (administrador, vendedor, bodega) y solo muestra ítems del menú permitidos.
- En las vistas se repiten comprobaciones de rol cuando la acción es sensible (ej. eliminar cliente solo administrador; “Mis ventas” solo vendedor con usuario_id).

### 3.3 Configuración

- **config.json** (raíz del proyecto): guarda, entre otros, `umbral_stock_bajo`.
- **Util.config_app**: `cargar()`, `guardar()`, `get_umbral_stock_bajo()`, `set_umbral_stock_bajo()`.
- **Modulo.Config**: Clase alternativa para cargar/guardar JSON; la configuración de aplicación principal usa `config_app`.

---

## 4. Diagramas

Los diagramas en formato Mermaid se encuentran en:

- **Diagrama de clases:** `docs/diagramas/diagrama_clases.mmd`
- **Diagrama de casos de uso:** `docs/diagramas/diagrama_casos_uso.mmd`
- **Modelo Entidad-Relación:** `docs/diagramas/diagrama_er_bd.mmd`

Se pueden visualizar en cualquier visor que soporte Mermaid (GitHub, GitLab, VS Code con extensión, o [mermaid.live](https://mermaid.live)).

---

## 5. Resumen

| Aspecto | Decisión |
|--------|----------|
| **Patrón** | Arquitectura en capas con MVC simplificado (Vista + Controlador en formularios, Modelo en Modulo). |
| **Presentación** | Tkinter; una ventana principal (MainMenu) y vistas embebidas (Frames) por módulo. |
| **Lógica de negocio** | Clases en `Modulo/` que usan `ConexionDB` y contienen la lógica y el SQL. |
| **Datos** | PostgreSQL; esquema en `sql/`; conexión por operación (sin pool en la implementación actual). |
| **Utilidades** | Paleta, imágenes, configuración y validaciones en `Util/`. |

Esta estructura permite mantener el proyecto ordenado, con responsabilidades claras por carpeta y una dependencia unidireccional desde la interfaz hacia el modelo y la base de datos.
