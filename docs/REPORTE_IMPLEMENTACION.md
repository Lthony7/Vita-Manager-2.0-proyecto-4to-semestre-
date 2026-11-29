# Reporte de Implementación - VITA MANAGER

> **Reporte del sistema de escritorio legado.** No representa la implementación actual web; consulte [estado del desarrollo](development/PROGRESS.md) y [pruebas ejecutadas](09_PRUEBAS/PRUEBAS.md).

**Proyecto:** VITA MANAGER - Sistema de Gestión  
**Versión:** 1.0  
**Fecha:** Febrero 2026

---

## 1. Resumen ejecutivo

VITA MANAGER es una aplicación de escritorio desarrollada en **Python** con **Tkinter** (interfaz) y **PostgreSQL** (persistencia). El reporte describe los **módulos principales**, la **integración entre componentes**, el **plan de pruebas** y los **casos de prueba de unidad** para funciones críticas, así como la **verificación de la integración front-end / base de datos**.

---

## 2. Módulos principales

### 2.1 Capa de infraestructura

| Módulo | Archivo | Descripción |
|--------|---------|-------------|
| **ConexionDB** | `Conexion/conexion_bd.py` | Clase estática que proporciona conexiones a PostgreSQL (host, user, password, database, port). Método `obtener_conexion()` devuelve un objeto de conexión psycopg2 o `None` en caso de error. Todas las operaciones de BD pasan por esta capa. |

### 2.2 Capa de lógica de negocio (Modulo)

| Módulo | Archivo | Descripción |
|--------|---------|-------------|
| **Login** | `Modulo/Login.py` | Valida credenciales contra la tabla `usuarios`. Recibe usuario y contraseña; `validar()` ejecuta `SELECT id, rol, nombres, apellidos` y devuelve un diccionario con los datos del usuario o `None` si falla. |
| **Usuarios** | `Modulo/Usuarios.py` | CRUD de usuarios (username, password, rol, nombres, apellidos). Control por rol: solo administrador puede crear, actualizar y eliminar. Incluye `cambiar_password(usuario_id, password_actual, password_nueva)` para el usuario en sesión. |
| **Clientes** | `Modulo/Clientes.py` | CRUD de clientes (cédula, nombres, apellidos, telefono, direccion). `listar()`, `nuevo_cliente()`, `actualizar()`, `eliminar()`, `buscar(filtro)`, `buscar_por_nombre(filtro)`. Validación de campos obligatorios en creación/actualización. |
| **Productos** | `Modulo/Productos.py` | CRUD de productos (marca, stock, precio). `listar()`, `guardar()`, `actualizar()`, `eliminar()`, `registrar_ingreso(producto_id, cantidad)` para aumentar stock (inventario). |
| **Ventas** | `Modulo/Ventas.py` | Registro de ventas y vinculación a facturas. `obtener_cliente_por_codigo()`, `stock_disponible(producto_id)`, `registrar(cliente_id, producto_id, cantidad)` (descuenta stock), `listar()`, `listar_por_factura()`, `registrar_con_factura()` (crea factura y líneas), `devolver_stock_por_factura()`, `modificar_factura()`. |
| **Facturas** | `Modulo/Facturas.py` | Cabecera de pedido con código único FAC-AAAA-NNNN. `_generar_codigo()`, `crear(cliente_id, total, vendedor_id)`, `marcar_pagada()`, `anular()`, `obtener_por_id()`, `listar(filtro_estado)`, `facturas_por_vendedor(vendedor_id)`. Manejo de comprobante_ruta y vendedor_id. |
| **Reportes** | `Modulo/Reportes.py` | Consultas agregadas: `estadisticas_dashboard()` (ventas hoy, facturas pendientes, clientes, productos, stock bajo con umbral configurable), `ventas_por_fecha()`, `productos_mas_vendidos()`, `clientes_frecuentes()`, `facturas_por_vendedor()`. |
| **Config** | `Modulo/Config.py` | Carga y guardado de JSON (archivo configurable). Alternativa/legacy; la configuración de aplicación usa principalmente `Util.config_app`. |

### 2.3 Capa de presentación (Formularios)

| Módulo | Archivo | Descripción |
|--------|---------|-------------|
| **FormLoginDesigner** | `Formularios/formulario_login.py` | Ventana de login (Tk): campos usuario/contraseña, botón Ingresar. Llama a `Login(usuario, password).validar()`; si es correcto, destruye la ventana y abre `MainMenu` con datos del usuario (id, nombres, apellidos, rol). |
| **MainMenu** | `Formularios/Menu_principal.py` | Ventana principal (Toplevel): sidebar con opciones según rol (permisos por administrador/vendedor/bodega), área de contenido y carga dinámica de vistas. Incluye pantalla de inicio (dashboard) con estadísticas desde `Reportes.estadisticas_dashboard()` y gráfico (matplotlib). |
| **ClientesView** | `Formularios/formulario_clientes.py` | Formulario de clientes: panel de edición (LabelFrame) y tabla Treeview. Usa `Clientes`: `listar()`, `guardar()`, `actualizar()`, `eliminar()`, `buscar_por_nombre()`. Validación en vista (cédula, nombres, apellidos); eliminación solo para rol administrador. |
| **UsuariosView** | `Formularios/formulario_usuarios.py` | Gestión de usuarios: panel Edición (ID, usuario, rol) y tabla. Usa `Usuarios`: listar, actualizar, eliminar, nuevo_usuario (ventana modal). Solo administrador ve opción de nuevo usuario y eliminar. |
| **ProductosView** | `Formularios/formulario_productos.py` | CRUD de productos en interfaz; usa `Productos` para listar, guardar, actualizar, eliminar. |
| **VentasView** | `Formularios/formulario_ventas.py` | Registro de ventas: selección de cliente, productos y cantidades, total. Usa `Ventas`, `Facturas`, `Clientes`, `Productos`; puede generar factura y asociar vendedor (usuario_id). |
| **FacturasView** | `Formularios/formulario_facturas.py` | Listado y detalle de facturas; marcar pagada, anular (solo admin). Usa `Facturas` y `Ventas` (listar por factura, devolver stock al anular). |
| **InventarioView** | `Formularios/formulario_inventario.py` | Consulta de productos y stock; registro de ingreso de stock. Usa `Productos.listar()` y `Productos.registrar_ingreso()`. |
| **ReportesView** | `Formularios/formulario_reportes.py` | Selección de tipo de informe y visualización (tabla, gráfico). Usa `Reportes` (ventas por fecha, productos más vendidos, clientes frecuentes, facturas por vendedor “Mis ventas”). Umbral de stock bajo desde `Util.config_app`. |
| **ConfigView** | `Formularios/formulario_config.py` | Configuración: umbral de stock bajo (`config_app`), cambiar contraseña (`Usuarios.cambiar_password`), exportar respaldo JSON (lectura desde BD vía conexión y escritura a archivo). |

### 2.4 Utilidades

| Módulo | Archivo | Descripción |
|--------|---------|-------------|
| **paleta** | `Util/paleta.py` | Diccionario `PALETA_VITA` con colores (COL_BG, COL_PANEL, COL_HEADER, COL_BTN, etc.) usados en todos los formularios. |
| **generico** | `Util/generico.py` | Funciones: `leer_imagen()`, `centrar_ventana()`, `add_watermark()` (opcional). |
| **config_app** | `Util/config_app.py` | Carga/guardado de `config.json` (raíz del proyecto). `cargar()`, `guardar()`, `get_umbral_stock_bajo()`, `set_umbral_stock_bajo()`. Usado por Reportes y ConfigView. |
| **Validaciones** | `Util/Validaciones.py` | Reglas de validación reutilizables (si existen en el proyecto). |

---

## 3. Integración de componentes

### 3.1 Flujo de datos (cadena de llamadas)

```
Usuario (GUI)  →  Formulario (Vista)  →  Módulo (Modelo)  →  ConexionDB  →  PostgreSQL
                     ↑                        ↑
                Validación UI           Lógica de negocio
                Mensajes (messagebox)   SQL (cursor.execute)
```

- **Entrada:** El usuario interactúa con controles Tkinter (Entry, Button, Treeview). Los eventos (clic, Enter) llaman a métodos de la vista (ej. `guardar()`, `actualizar()`, `verificar()`).
- **Vista → Modelo:** La vista obtiene valores de `StringVar`/widgets, realiza validaciones básicas (campos vacíos, formato) y llama a métodos del modelo (ej. `self.modelo.nuevo_cliente(...)`, `login_proc.validar()`).
- **Modelo → BD:** El modelo usa `ConexionDB.obtener_conexion()`, crea un cursor, ejecuta SQL (SELECT/INSERT/UPDATE/DELETE), hace commit o rollback y cierra cursor y conexión. Devuelve datos (listas, diccionarios) o booleanos/None.
- **Vista ← Modelo:** La vista recibe el resultado y actualiza la interfaz (llenar tabla con `listar()`, mostrar messagebox de éxito/error, limpiar formulario).

### 3.2 Puntos de integración críticos

| Integración | Componentes | Comportamiento |
|-------------|-------------|----------------|
| Login → Menú principal | FormLoginDesigner, Login, MainMenu | `validar()` devuelve dict con id, rol, nombres, apellidos; la vista destruye la ventana de login y crea MainMenu pasando esos datos y usuario_id para permisos y “Mis ventas”. |
| Dashboard → Reportes | MainMenu._build_inicio(), Reportes | `Reportes().estadisticas_dashboard()` obtiene cifras desde la BD; el dashboard muestra tarjetas y gráfico. Depende de conexión activa. |
| Clientes formulario ↔ BD | ClientesView, Clientes, ConexionDB | listar/guardar/actualizar/eliminar/buscar reflejados en la tabla y en la tabla `clientes`. |
| Ventas + Facturas | VentasView, Ventas, Facturas | Registrar venta con factura: creación de cabecera (Facturas.crear) y líneas (Ventas asociadas a factura_id); vendedor_id opcional desde sesión. |
| Factura anulada → Stock | FacturasView, Facturas, Ventas | Al anular, se llama a `Ventas.devolver_stock_por_factura()` para restituir cantidades a `productos`. |
| Reportes y umbral | ReportesView, Reportes, config_app | `get_umbral_stock_bajo()` se usa en Reportes para contar productos con stock bajo; ConfigView permite modificar y guardar el umbral. |

### 3.3 Dependencias entre módulos

- **Formularios** dependen de **Modulo** (y de **Util** para paleta y helpers). No acceden directamente a ConexionDB salvo ConfigView para el respaldo JSON.
- **Modulo** depende de **Conexion** (ConexionDB). Reportes y ConfigView usan **Util.config_app**.
- **Conexion** no depende de Modulo ni Formularios.
- No hay ciclos: la arquitectura es en capas unidireccional.

---

## 4. Plan de pruebas

### 4.1 Objetivos

- Verificar que las **funciones críticas** del modelo se comportan correctamente con datos conocidos (pruebas de unidad).
- Verificar que la **integración** entre la interfaz y la base de datos mantiene consistencia (flujos de extremo a extremo y pruebas de integración).
- Verificar **permisos por rol** (administrador, vendedor, bodega) en las pantallas y acciones sensibles.
- Documentar los **casos de prueba** ejecutados y el criterio de verificación para la integración front-end / BD.

### 4.2 Alcance

- **Incluido:** Módulos de negocio (Login, Clientes, Productos, Usuarios, Ventas, Facturas, Reportes), flujos de integración vista–modelo–BD, control de acceso por rol.
- **Excluido (o secundario):** Pruebas de estrés/rendimiento, pruebas de seguridad exhaustivas (ej. inyección SQL), automatización completa con frameworks de UI.

### 4.3 Tipos de pruebas

| Tipo | Descripción | Responsable / Herramienta |
|------|-------------|----------------------------|
| **Unidad** | Pruebas sobre métodos de clases del Modulo con BD de pruebas o mocks de conexión. | pytest (o unittest); BD de pruebas con datos controlados. |
| **Integración** | Flujos completos: desde la acción en la GUI hasta el cambio en la BD (y lectura de vuelta). | Ejecución manual o scripts que simulan llamadas modelo + verificación en BD. |
| **Interfaz (UI)** | Login, navegación por rol, CRUD en cada formulario, mensajes de error y permisos. | Prueba manual con checklist. |
| **Regresión** | Repetir casos críticos tras cambios (permisos, facturación, stock). | Misma batería de casos de integración y unidad. |

### 4.4 Criterios de aceptación

- Todas las pruebas de unidad definidas para funciones críticas pasan con datos de prueba válidos e inválidos según el caso.
- Los flujos de integración documentados (login → dashboard, cliente CRUD, venta con factura, anulación y stock) se ejecutan y se verifica el estado en la BD.
- Los roles restringen correctamente las pantallas visibles y las acciones (ej. solo administrador elimina clientes y anula facturas).

---

## 5. Casos de prueba de unidad (funciones críticas)

Las siguientes pruebas se enfocan en la **capa Modulo** (lógica de negocio y acceso a datos). Se asume una BD de pruebas con datos conocidos o fixtures (ej. usuario admin, cliente y producto de prueba).

| Id | Módulo | Función / flujo | Caso de prueba | Entrada | Resultado esperado | Verificación |
|----|--------|------------------|----------------|---------|--------------------|--------------|
| UT-01 | Login | `validar()` | Credenciales correctas | usuario="admin", password="admin" | dict con id, rol, nombres, apellidos | `validar()` no es None; keys id, rol, nombres, apellidos |
| UT-02 | Login | `validar()` | Credenciales incorrectas | usuario="admin", password="wrong" | None | `validar()` es None |
| UT-03 | Login | `validar()` | Usuario vacío | usuario="", password="x" | None o comportamiento definido | No excepción; resultado coherente |
| UT-04 | Clientes | `listar()` | Listar todos | — | list de tuplas (id, cedula, nombres, apellidos, telefono, direccion) | Longitud ≥ 0; cada elemento con 6 campos |
| UT-05 | Clientes | `nuevo_cliente()` | Crear cliente válido | cedula="0999999999", nombres="Prueba", apellidos="Unit" | True | True; SELECT en BD devuelve el nuevo registro |
| UT-06 | Clientes | `nuevo_cliente()` | Campos obligatorios vacíos | cedula="", nombres="A", apellidos="B" | False | False; no INSERT en BD |
| UT-07 | Clientes | `actualizar()` | Actualizar cliente existente | id=1, cedula/nombres/apellidos válidos | True | True; UPDATE en BD; datos leídos coinciden |
| UT-08 | Clientes | `eliminar()` | Eliminar cliente existente | id de cliente de prueba | True | True; SELECT ya no devuelve ese id |
| UT-09 | Clientes | `buscar_por_nombre()` | Búsqueda con resultado | filtro="Juan" | list con al menos un cliente que contenga "Juan" | Lista no vacía; nombres o apellidos contienen filtro |
| UT-10 | Productos | `listar()` | Listar productos | — | list de (id, marca, stock, precio) | Longitud ≥ 0; 4 campos por fila |
| UT-11 | Productos | `guardar()` | Crear producto | marca="Prod Test", stock=10, precio=1.50 | True | True; producto existe en BD |
| UT-12 | Productos | `registrar_ingreso()` | Aumentar stock | producto_id existente, cantidad=5 | True | Stock en BD = stock_anterior + 5 |
| UT-13 | Ventas | `stock_disponible()` | Stock existente | producto_id válido | int ≥ 0 | Coincide con campo stock en productos |
| UT-14 | Ventas | `registrar()` | Venta válida (stock suficiente) | cliente_id, producto_id, cantidad ≤ stock | float (total) | INSERT en ventas; stock de producto disminuido en cantidad |
| UT-15 | Ventas | `registrar()` | Stock insuficiente | cantidad > stock | None | No INSERT; stock sin cambios |
| UT-16 | Facturas | `_generar_codigo()` / `crear()` | Crear factura | cliente_id, total=100.00, vendedor_id=None | (factura_id, codigo) con codigo tipo FAC-AAAA-NNNN | INSERT en facturas; codigo único |
| UT-17 | Facturas | `marcar_pagada()` | Marcar factura pagada | factura_id existente, metodo_pago="Efectivo" | True | estado='pagado' en BD |
| UT-18 | Facturas | `anular()` | Anular factura pendiente | factura_id pendiente con ventas | True | estado='anulada'; stock restituido (devolver_stock) |
| UT-19 | Reportes | `estadisticas_dashboard()` | Dashboard con BD disponible | — | dict con ventas_hoy, total_ventas_hoy, facturas_pendientes, total_clientes, total_productos, productos_stock_bajo | Todas las keys presentes; valores numéricos coherentes con BD |
| UT-20 | Usuarios | `cambiar_password()` | Contraseña correcta | usuario_id, password_actual correcto, password_nueva | True | UPDATE en usuarios; siguiente login con password_nueva funciona |

---

## 6. Verificación de la integración front-end y base de datos

### 6.1 Enfoque de verificación

La integración entre la **interfaz (front-end)** y la **base de datos** se verifica mediante:

1. **Pruebas manuales de flujo completo** para los escenarios críticos, comprobando en la BD el resultado de las acciones realizadas desde la GUI.
2. **Trazabilidad** entre lo que muestra la pantalla y lo que persiste en PostgreSQL (lectura antes/después de cada acción).
3. **Comprobación de permisos** en la interfaz y, cuando aplica, en la lógica del modelo (ej. eliminación de cliente solo administrador).

### 6.2 Tabla: verificación integración front-end / BD

| Id | Flujo (acción en GUI) | Pasos | Verificación en BD |
|----|------------------------|-------|---------------------|
| INT-01 | Login exitoso | 1) Ingresar usuario y contraseña válidos. 2) Clic en Ingresar. 3) Ver menú principal con opciones según rol. | `SELECT id, username, rol FROM usuarios WHERE username=?` devuelve el usuario; rol coincide con menú mostrado. |
| INT-02 | Crear cliente | 1) Ir a Clientes. 2) Completar Cédula, Nombres, Apellidos. 3) Guardar (o + NUEVO CLIENTE y guardar). 4) Ver mensaje de éxito y fila en tabla. | `SELECT * FROM clientes ORDER BY id DESC LIMIT 1` devuelve el nuevo registro con los mismos datos. |
| INT-03 | Actualizar cliente | 1) Seleccionar cliente en tabla. 2) Modificar campos. 3) ACTUALIZAR. 4) Ver mensaje y tabla actualizada. | `SELECT * FROM clientes WHERE id=?` con los datos modificados. |
| INT-04 | Eliminar cliente (admin) | 1) Rol administrador. 2) Seleccionar cliente. 3) Eliminar Selección y confirmar. 4) Cliente desaparece de la tabla. | `SELECT * FROM clientes WHERE id=?` no devuelve filas. |
| INT-05 | Eliminar cliente (vendedor) | 1) Rol vendedor. 2) Ir a Clientes. | No se muestra botón "Eliminar Selección" (o al intentar acción se muestra mensaje de permiso). No se ejecuta DELETE por esta vía. |
| INT-06 | Registrar venta y generar factura | 1) Ventas: elegir cliente, agregar productos y cantidades. 2) Generar factura. 3) Ver código FAC-AAAA-NNNN y mensaje. | `facturas`: nueva fila con codigo, cliente_id, total, estado='pendiente_pago'. `ventas`: filas con factura_id igual al id de esa factura; `productos`: stock descontado por cantidades vendidas. |
| INT-07 | Marcar factura como pagada | 1) Facturas: seleccionar factura pendiente. 2) Marcar como pagada (y opcional método de pago). 3) Ver actualización en lista. | `facturas`: estado='pagado', metodo_pago actualizado. |
| INT-08 | Anular factura (admin) | 1) Rol administrador. 2) Facturas: seleccionar factura pendiente. 3) Anular. 4) Estado pasa a anulada. | `facturas`: estado='anulada'. `productos`: stock de los productos de esa factura aumentado en las cantidades devueltas. |
| INT-09 | Dashboard (Inicio) | 1) Iniciar sesión. 2) Ver pantalla Inicio con tarjetas (ventas hoy, facturas pendientes, clientes, productos, stock bajo). | Valores mostrados coinciden con: `SELECT COUNT(*), SUM(total) FROM ventas WHERE DATE(fecha)=CURRENT_DATE`; `SELECT COUNT(*) FROM facturas WHERE estado='pendiente_pago'`; conteos de clientes, productos, y productos con stock < umbral. |
| INT-10 | Reporte “Mis ventas” (vendedor) | 1) Rol vendedor, usuario_id en sesión. 2) Reportes → Mis ventas. 3) Ver listado de facturas. | Filas mostradas = `SELECT * FROM facturas WHERE vendedor_id=?` (usuario_id del vendedor). |
| INT-11 | Config: umbral de stock bajo | 1) Config.: cambiar umbral (ej. 50). 2) Guardar umbral. 3) Ir a Inicio o Reportes. | `config.json` contiene umbral_stock_bajo; dashboard/reportes muestran cantidad de productos con stock < ese valor. |
| INT-12 | Config: cambiar contraseña | 1) Config.: contraseña actual, nueva y confirmación. 2) Cambiar contraseña. 3) Cerrar sesión y volver a entrar con nueva contraseña. | `usuarios`: campo password actualizado; login con nueva contraseña exitoso. |

### 6.3 Resumen de verificación

- **Conexión:** Todas las operaciones que leen o escriben datos pasan por `ConexionDB.obtener_conexion()`. La caída de la BD o credenciales incorrectas se traduce en `None` o excepciones manejadas; la interfaz no debe colgarse (mensajes o valores por defecto según implementación).
- **Consistencia:** Los flujos INT-02 a INT-08 e INT-12 comprueban que lo mostrado en la GUI y lo persistido en la BD son coherentes (CRUD, facturación, stock).
- **Roles:** INT-04, INT-05 e INT-08 verifican que las acciones sensibles (eliminar cliente, anular factura) solo están disponibles o efectivas para el rol correcto, alineado con la integración front-end y reglas de negocio en el modelo.

---

## 7. Conclusiones y recomendaciones

- La **arquitectura en capas** (Presentación → Modulo → Conexion → PostgreSQL) permite ubicar con claridad las responsabilidades y los puntos de integración.
- Las **pruebas de unidad** de la tabla anterior cubren las funciones críticas de negocio y acceso a datos; se recomienda automatizarlas (pytest + BD de pruebas o mocks de ConexionDB) y ejecutarlas en integración continua.
- La **verificación de integración front-end / BD** descrita en la sección 6 puede documentarse como checklist de aceptación y repetirse como regresión tras cambios en formularios, módulos o esquema de BD.
- **Recomendación:** Introducir pruebas automatizadas de integración (scripts que invoquen el modelo con una BD de pruebas y comprueben resultados con SQL) para reducir el esfuerzo de regresión manual.

---

*Documento generado a partir del análisis del codebase de VITA MANAGER (Formularios, Modulo, Conexion, Util).*
