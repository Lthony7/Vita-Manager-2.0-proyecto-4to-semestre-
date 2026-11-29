# Manual de Usuario — VITA MANAGER

> **Manual del cliente de escritorio legado (versión 1.0).** No describe la nueva web. Para el acceso actual consulte [Manual web](10_MANUALES/MANUAL_USUARIO.md).

**Sistema de Gestión — Versión 1.0**

Bienvenido al manual de VITA MANAGER. Este documento te guía para instalar, usar y resolver problemas habituales de la aplicación. Si es tu primera vez, te recomendamos leer la **Introducción** y la **Instalación** antes de pasar a la **Guía de uso**.

---

## 1. Introducción

### ¿Qué es VITA MANAGER?

**VITA MANAGER** es una aplicación de escritorio que te permite llevar el control de tu negocio en un solo lugar: clientes, productos, ventas, facturas, inventario y reportes. Está pensada para pequeños negocios, tiendas o puntos de venta que necesitan facturar, controlar stock y ver estadísticas de forma sencilla.

### ¿Qué puedo hacer con la aplicación?

- **Iniciar sesión** con usuario y contraseña, según tu rol (Administrador, Vendedor o Bodega).
- **Gestionar clientes:** dar de alta, editar y buscar clientes (cédula, nombres, apellidos, teléfono, dirección).
- **Gestionar productos:** mantener el catálogo (marca, stock, precio) y registrar ingresos de inventario.
- **Registrar ventas:** armar pedidos por cliente, agregar productos y cantidades, y generar facturas con código único (FAC-AAAA-NNNN).
- **Gestionar facturas:** ver listado, marcar como pagadas (con método de pago y comprobante si aplica), y en su caso anular facturas (solo Administrador).
- **Consultar inventario** y ver qué productos tienen stock bajo.
- **Ver reportes:** ventas por fecha, productos más vendidos, clientes frecuentes, alerta de stock bajo y, si eres vendedor, **Mis ventas**.
- **Configurar** el umbral de stock bajo, cambiar tu contraseña y exportar un respaldo de datos (clientes, productos, facturas) en JSON.

### ¿Quién puede usar qué?

La aplicación distingue tres roles:

| Rol | Qué puede hacer |
|-----|------------------|
| **Administrador** | Acceso a todo: usuarios, clientes, productos, ventas, facturas, reportes, inventario y configuración. Puede eliminar clientes, anular facturas y crear otros usuarios. |
| **Vendedor** | Inicio, clientes, productos, ventas, facturas y reportes (incluido «Mis ventas»). No puede gestionar usuarios ni inventario ni configuración. No puede eliminar clientes. |
| **Bodega** | Inicio, inventario y reportes (productos más vendidos, alerta de stock bajo). Enfocado en stock y estadísticas. |

---

## 2. Instalación

### Requisitos previos

Antes de ejecutar VITA MANAGER necesitas tener instalado en tu equipo:

| Requisito | Descripción |
|-----------|-------------|
| **Python** | Versión **3.10 o superior**. Puedes comprobarlo abriendo una terminal y escribiendo: `python --version` (o `py -3 --version` en Windows). |
| **PostgreSQL** | Base de datos **PostgreSQL** instalada y en ejecución (por ejemplo en `localhost`, puerto 5432). |
| **Espacio en disco** | Suficiente para el proyecto, la base de datos y los respaldos que generes. |

### Pasos para instalar

#### Paso 1: Obtener el proyecto

- Si tienes el proyecto en una carpeta (por ejemplo `Proyecto_Vita_Manager`), ábrela en tu equipo.
- Si usas Git: clona el repositorio en la ruta donde quieras trabajar.

#### Paso 2: Crear la base de datos en PostgreSQL

1. Abre el cliente de PostgreSQL (por ejemplo **pgAdmin** o la consola **psql**).
2. Crea una base de datos llamada `vita_manager`:
   ```sql
   CREATE DATABASE vita_manager;
   ```
3. Conéctate a esa base de datos y ejecuta los scripts SQL en este orden (desde la carpeta del proyecto):
   - Primero las tablas:  
     `sql/01_crear_tablas.sql`
   - Luego las migraciones (si las tienes):  
     `sql/migracion_clientes_telefono_direccion.sql`  
     `sql/migracion_facturas.sql`  
     `sql/migracion_comprobantes_anulada.sql`  
     `sql/migracion_vendedor_facturas.sql`
   - Opcional, usuarios de prueba:  
     `sql/04_datos_demo_usuarios.sql`  
   - Opcional, productos y clientes de ejemplo:  
     `sql/02_datos_demo_productos.sql`  
     `sql/03_datos_demo_clientes.sql`

   En **psql** puedes usar, por ejemplo (ajustando la ruta):
   ```bash
   psql -U postgres -d vita_manager -f sql/01_crear_tablas.sql
   psql -U postgres -d vita_manager -f sql/04_datos_demo_usuarios.sql
   ```
   Si usas otro usuario o contraseña de PostgreSQL, recuerda que luego tendrás que configurarlos en la aplicación (ver más abajo).

#### Paso 3: Instalar dependencias de Python

1. Abre una terminal (o *símbolo del sistema*) y sitúate en la carpeta del proyecto, por ejemplo:
   ```bash
   cd C:\ruta\Proyecto_Vita_Manager
   ```
2. Crea un entorno virtual (recomendado):
   ```bash
   python -m venv .venv
   ```
3. Activa el entorno virtual:
   - En **Windows (PowerShell):**  
     `.venv\Scripts\Activate.ps1`
   - En **Windows (CMD):**  
     `.venv\Scripts\activate.bat`
   - En **Linux/Mac:**  
     `source .venv/bin/activate`
4. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
   Esto instalará, entre otras,: psycopg2 (PostgreSQL), Pillow (imágenes), reportlab (PDF) y matplotlib (gráficos).

#### Paso 4: Configurar la conexión a la base de datos (si es necesario)

Por defecto la aplicación intenta conectarse a:

- **Servidor:** localhost  
- **Base de datos:** vita_manager  
- **Usuario:** postgres  
- **Puerto:** 5432  

Si tu instalación de PostgreSQL usa otro usuario, contraseña o servidor, debes editar el archivo:

`Conexion/conexion_bd.py`

y ajustar los valores dentro de `psycopg2.connect()` (host, user, password, database, port) según tu entorno.

#### Paso 5: Ejecutar la aplicación

En la misma terminal, con el entorno virtual activado y desde la carpeta del proyecto, ejecuta:

```bash
python main.py
```

Debería abrirse la ventana de **Inicio de sesión**. Si tienes datos de prueba, puedes usar por ejemplo usuario **admin** y contraseña **admin** (según lo definido en `04_datos_demo_usuarios.sql`). En producción, usa las credenciales que te haya dado el administrador del sistema.

---

## 3. Guía de uso

### 3.1 Iniciar sesión

1. Ejecuta la aplicación (`python main.py`).
2. En la pantalla de **Bienvenido**:
   - Escribe tu **Usuario** (nombre de usuario).
   - Escribe tu **Contraseña**.
3. Pulsa **Ingresar** (o la tecla **Enter**).
4. Si los datos son correctos, verás un mensaje de bienvenida con tu nombre y rol, y se abrirá la ventana principal (**VITA MANAGER - Sistema de Gestión**). En la parte superior se muestra tu nombre de usuario y tu rol.
5. Para salir en cualquier momento, usa el botón **Cerrar sesión** en la barra superior.

**Consejo:** Si aparece «Usuario o contraseña incorrectos», revisa que no tengas mayúsculas/minúsculas o espacios de más. Si acabas de instalar, asegúrate de haber ejecutado el script de usuarios (por ejemplo `04_datos_demo_usuarios.sql`).

---

### 3.2 Menú principal y pantalla de Inicio

Tras iniciar sesión verás:

- **Barra superior:** Título «VITA MANAGER», tu usuario y rol, y el botón **Cerrar sesión**.
- **Menú lateral (sidebar):** En la parte izquierda aparecen las opciones según tu rol, por ejemplo:
  - **Inicio**
  - **Usuarios** (solo Administrador)
  - **Clientes**
  - **Productos**
  - **Ventas**
  - **Facturas**
  - **Reportes**
  - **Inventario**
  - **Config.** (configuración)

Al hacer clic en una opción, el contenido de la derecha cambia a esa sección.

**Pantalla de Inicio (Dashboard):**

- Muestra un saludo con tu nombre y la leyenda «Resumen del sistema».
- Tarjetas con: **Ventas hoy**, **Facturas pendientes**, **Clientes**, **Productos**, **Stock bajo** (productos por debajo del umbral configurado).
- Un gráfico de barras con un resumen visual de esas cifras.

---

### 3.3 Gestión de clientes

1. En el menú lateral, haz clic en **Clientes**.
2. Verás dos zonas:
   - **Datos del Cliente** (panel izquierdo): campos para ID, Cédula, Nombres, Apellidos, Teléfono, Dirección, y botones **+ NUEVO CLIENTE**, **ACTUALIZAR**, **Eliminar Selección** (solo Administrador) y **Limpiar Campos**.
   - **Buscar y tabla** (derecha): caja «Buscar (ID o nombre)», botones **Filtrar** y **Mostrar todo**, y la tabla con los clientes.

**Dar de alta un cliente:**

1. Pulsa **+ NUEVO CLIENTE** (o deja el ID vacío y rellena los datos).
2. Completa **Cédula**, **Nombres** y **Apellidos** (obligatorios). Opcionalmente **Teléfono** y **Dirección**.
3. Pulsa **ACTUALIZAR** (o el botón de guardar que corresponda en la ventana de nuevo cliente). Deberías ver el mensaje «Cliente guardado» y el cliente en la tabla.

**Editar un cliente:**

1. En la tabla, haz clic en la fila del cliente.
2. Los datos se cargarán en el panel izquierdo. Modifica lo que necesites.
3. Pulsa **ACTUALIZAR**. Verás «Datos actualizados».

**Buscar clientes:**

1. Escribe en «Buscar (ID o nombre)» un número (ID) o parte del nombre.
2. Pulsa **Filtrar**. Para volver a ver todos, pulsa **Mostrar todo**.

**Eliminar un cliente (solo Administrador):**

1. Selecciona el cliente en la tabla.
2. Pulsa **Eliminar Selección**.
3. Confirma en el mensaje. El cliente se borrará de la lista y de la base de datos.

Si no eres Administrador, el botón no estará visible o verás el mensaje «Solo el administrador puede eliminar clientes.»

---

### 3.4 Gestión de productos e inventario

**Productos (catálogo):**

- Desde el menú, entra en **Productos** (o **Inventario**, según cómo esté organizado tu menú).
- Verás la lista de productos (ID, marca, stock, precio). Puedes agregar, editar y eliminar productos si tu rol lo permite.

**Registrar ingreso de stock (Inventario):**

1. Entra en **Inventario**.
2. Selecciona un producto en la lista.
3. Indica la **cantidad** a ingresar (número entero, al menos 1).
4. Pulsa el botón para **Registrar ingreso** (o similar). Verás un mensaje de confirmación y el stock se actualizará.

Si intentas ingresar una cantidad no válida, la aplicación te pedirá que la corrigas.

---

### 3.5 Registrar una venta y generar factura

1. En el menú, haz clic en **Ventas**.
2. **Cargar cliente:** En «Código (ID o cédula)» escribe el **ID** del cliente o su **cédula**, y pulsa **Cargar cliente**. Debe aparecer el nombre del cliente debajo. Si no existe, verás un mensaje de error.
3. **Armar el pedido:**
   - En la tabla de **Productos**, selecciona un producto.
   - Indica la **Cantidad** (por defecto 1).
   - Pulsa **Agregar al pedido**. La línea aparecerá en «Pedido actual» con el subtotal.
   - Repite para más productos. Puedes **Quitar** líneas o **Modificar cantidad** si tu pantalla lo permite.
4. Revisa el **total** del pedido.
5. Pulsa **Generar factura**. Se creará una factura con código tipo **FAC-2026-0001** y se descontará el stock. Verás un mensaje con el código; el cliente puede pagar después.

**Importante:** No podrás agregar más cantidad de un producto de la que haya en stock. Si no hay stock suficiente, la aplicación te avisará.

---

### 3.6 Gestión de facturas

1. En el menú, haz clic en **Facturas**.
2. Verás el **Listado de facturas** (código, cliente, fecha, total, estado).
3. **Actualizar:** Pulsa **Actualizar** para refrescar la lista.
4. **Ver detalle:** Selecciona una factura y pulsa **Ver detalle** (o doble clic en la fila) para ver sus líneas (productos y cantidades).
5. **Marcar como pagada:**
   - Selecciona una factura en estado **pendiente_pago**.
   - Usa la opción para marcar como pagada (por ejemplo en «Acciones factura» o en el detalle).
   - Elige el **método de pago** (Efectivo, Transferencia, Tarjeta, etc.). Si es Transferencia o Tarjeta, la aplicación puede pedirte adjuntar comprobante o voucher.
6. **Anular factura (solo Administrador):**
   - Selecciona la factura y entra en **Acciones factura**.
   - Elige **Eliminar por completo** (anular). Confirma. La factura pasará a estado **anulada** y el stock de los productos se devolverá.

---

### 3.7 Reportes

1. En el menú, haz clic en **Reportes**.
2. En la parte izquierda verás los tipos de informe (según tu rol):
   - **Ventas por Fecha:** elige una fecha y genera el reporte.
   - **Mis ventas** (solo Vendedor): facturas asociadas a tu usuario.
   - **Productos más Vendidos:** ranking de productos por unidades vendidas.
   - **Clientes Frecuentes:** clientes con más compras.
   - **Alerta de Stock Bajo:** productos con stock por debajo del umbral configurado.
3. Haz clic en el tipo de informe que quieras. A la derecha se mostrará una tabla o gráfico con los datos. En algunos reportes puedes **exportar** a archivo (por ejemplo TXT o PDF si está disponible).

**Nota:** El umbral de «stock bajo» se configura en **Config.** (ver más abajo).

---

### 3.8 Gestión de usuarios (solo Administrador)

1. En el menú, haz clic en **Usuarios**.
2. Verás el listado de usuarios (ID, Usuario, Rol, Nombres, Apellidos) y el panel **Edición**.
3. **Crear usuario:** Pulsa **+ NUEVO USUARIO**, rellena Usuario, Contraseña, Nombres, Apellidos y Rol (Administrador, Vendedor, Bodega), y guarda.
4. **Editar:** Selecciona un usuario en la tabla, cambia Usuario o Rol en el panel y pulsa **ACTUALIZAR**.
5. **Eliminar:** Selecciona el usuario y pulsa **ELIMINAR**; confirma en el mensaje.

---

### 3.9 Configuración

1. En el menú, haz clic en **Config.** (Configuración).
2. **Umbral de stock bajo:** Indica a partir de qué cantidad un producto se considera «stock bajo» (por ejemplo 50). Pulsa **Guardar umbral**. Este valor se usa en Inicio y en Reportes.
3. **Cambiar mi contraseña:** Escribe tu contraseña actual, la nueva y la confirmación. Pulsa **Cambiar contraseña**. Si todo es correcto, verás «Contraseña actualizada correctamente».
4. **Exportar respaldo:** Pulsa **Exportar respaldo (JSON)** para guardar una copia de clientes, productos y facturas en un archivo con fecha. Útil para respaldos periódicos.

---

## 4. Solución de problemas

### Errores al iniciar la aplicación o al conectar con la base de datos

| Síntoma | Posible causa | Qué hacer |
|--------|----------------|-----------|
| La ventana no se abre o la aplicación se cierra al iniciar. | Python no está instalado o la versión es antigua. | Instala Python 3.10 o superior desde python.org y vuelve a ejecutar `python main.py`. |
| Mensaje de «Error de conexión» o la aplicación no carga datos. | PostgreSQL no está en ejecución o los datos de conexión son incorrectos. | 1) Comprueba que el servicio de PostgreSQL esté activo. 2) Revisa en `Conexion/conexion_bd.py` que host, usuario, contraseña, base de datos y puerto coincidan con tu instalación. 3) Verifica que la base de datos `vita_manager` exista y que hayas ejecutado los scripts SQL. |
| «No hay conexión a la base de datos» al exportar respaldo. | Misma causa que arriba. | Asegura la conexión a PostgreSQL como en el punto anterior y vuelve a intentar. |

### Errores al iniciar sesión

| Mensaje | Significado | Qué hacer |
|---------|-------------|-----------|
| «Por favor ingrese usuario y contraseña.» | Dejaste usuario o contraseña en blanco. | Escribe ambos campos y pulsa Ingresar. |
| «Usuario o contraseña incorrectos» | No existe ese usuario o la contraseña no coincide. | Revisa mayúsculas, minúsculas y espacios. Si acabas de instalar, ejecuta `04_datos_demo_usuarios.sql` o pide credenciales al administrador. |

### Errores en formularios (clientes, productos, ventas)

| Mensaje | Significado | Qué hacer |
|---------|-------------|-----------|
| «Cédula, Nombres y Apellidos son obligatorios.» | Faltan datos obligatorios al guardar o actualizar un cliente. | Completa Cédula, Nombres y Apellidos y vuelve a guardar. |
| «Seleccione un cliente de la tabla» | Intentaste actualizar sin haber elegido un cliente. | Haz clic en una fila de la tabla de clientes y luego actualiza. |
| «Solo el administrador puede eliminar clientes.» | Tu rol no permite eliminar. | Solo un usuario con rol Administrador puede eliminar clientes. |
| «Marca / Descripción es obligatorio» o «Stock y Precio deben ser números válidos.» | Datos de producto incompletos o incorrectos. | Rellena la marca y asegúrate de que stock y precio sean números válidos. |
| «Ingrese código de cliente (ID o cédula).» | En Ventas, no escribiste ningún código. | Escribe el ID o la cédula del cliente y pulsa Cargar cliente. |
| «No se encontró cliente con ese código.» | El ID o cédula no existe. | Verifica el número o créalo antes en Clientes. |
| «No hay stock suficiente. Disponible: X.» | Quieres vender más unidades de las que hay. | Reduce la cantidad o registra un ingreso de stock en Inventario. |
| «Primero cargue un cliente por código.» / «Agregue al menos un producto al pedido.» | Intentaste generar factura sin cliente o sin líneas. | Carga el cliente y agrega al menos un producto al pedido antes de generar la factura. |
| «No se pudo generar la factura (revisar stock o ejecutar migración de facturas).» | Error al crear la factura (stock o base de datos). | Revisa que haya stock y que hayas ejecutado los scripts de facturas en la BD (`migracion_facturas.sql`, etc.). |

### Errores en facturas

| Mensaje | Significado | Qué hacer |
|---------|-------------|-----------|
| «Seleccione una factura de la lista.» | No hay ninguna factura seleccionada. | Haz clic en una fila del listado de facturas y vuelve a intentar la acción. |
| «Para Transferencia debe adjuntar el comprobante de pago. Para Tarjeta debe adjuntar el voucher.» | Marcar como pagada con Transferencia/Tarjeta sin adjunto. | Adjunta el archivo del comprobante o voucher cuando la aplicación lo pida. |
| «No se pudo anular la factura.» | Error al anular (por ejemplo ya estaba anulada o hay un problema en BD). | Verifica el estado de la factura y que tengas rol Administrador. Si persiste, revisa la conexión a la base de datos. |

### Errores en inventario

| Mensaje | Significado | Qué hacer |
|---------|-------------|-----------|
| «Seleccione un producto de la lista.» | No hay producto seleccionado. | Selecciona una fila de la tabla de productos antes de registrar ingreso o editar. |
| «La cantidad debe ser un número entero.» / «La cantidad a ingresar debe ser al menos 1.» | Cantidad no válida. | Escribe un número entero mayor o igual a 1. |
| «No se pudo eliminar el producto (puede tener ventas o facturas asociadas).» | El producto tiene movimientos. | No se puede borrar si ya se usó en ventas/facturas. Puedes dejarlo con stock 0 o desactivarlo según tu política. |

### Errores en configuración y contraseña

| Mensaje | Significado | Qué hacer |
|---------|-------------|-----------|
| «Ingrese un valor entre 1 y 1000.» (umbral) | El umbral de stock bajo no está en rango. | Escribe un número entre 1 y 1000 y guarda. |
| «No hay usuario en sesión.» / «Ingrese la contraseña actual.» | Falta usuario o contraseña actual. | Asegúrate de haber iniciado sesión y de escribir bien tu contraseña actual. |
| «La nueva contraseña y la confirmación no coinciden.» | Los campos de nueva contraseña no son iguales. | Escribe exactamente la misma contraseña en «Nueva contraseña» y «Confirmar». |
| «No se pudo cambiar la contraseña.» | Contraseña actual incorrecta o error en BD. | Verifica la contraseña actual. Si es correcta y sigue fallando, revisa la conexión a la base de datos. |

### Otros mensajes

| Mensaje | Significado | Qué hacer |
|---------|-------------|-----------|
| «No tiene permiso.» | Intentaste acceder a una función de otro rol. | Usa solo las opciones que ves en tu menú según tu rol. |
| «El usuario ya existe o hubo error en la BD.» (usuarios) | Username duplicado o fallo al guardar. | Elige otro nombre de usuario o revisa la conexión y los datos. |
| «Para exportar a PDF instale: pip install reportlab» | Falta la librería para PDF. | En la terminal, con el entorno activado: `pip install reportlab`. |
| Gráfico no se muestra / «instale matplotlib» | Falta matplotlib. | Ejecuta: `pip install matplotlib`. |

---

## 5. Resumen rápido

- **Ejecutar la app:** desde la carpeta del proyecto, con Python y entorno activado: `python main.py`.
- **Primera vez:** crear la base de datos `vita_manager`, ejecutar los scripts SQL en el orden indicado y, si quieres datos de prueba, los de usuarios/productos/clientes.
- **Uso diario:** inicia sesión → elige la sección en el menú (Clientes, Ventas, Facturas, etc.) → realiza la acción (alta, edición, factura, reporte) y confirma con los botones correspondientes.
- **Problemas:** revisa primero usuario/contraseña, conexión a PostgreSQL y que los datos obligatorios estén completos; luego los mensajes de la aplicación en la sección **Solución de problemas**.

Si después de seguir este manual sigues teniendo un error que no aparece aquí, anota el mensaje exacto y en qué pantalla ocurre y contacta al responsable de soporte o al administrador del sistema con esa información.

---

*Manual de Usuario — VITA MANAGER. Documento generado a partir de la versión actual de la aplicación.*
