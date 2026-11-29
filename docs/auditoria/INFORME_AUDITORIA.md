# Informe de auditoría técnica — Vita Manager 2.0

**Fecha de inspección:** 2026-11-28  
**Alcance:** revisión estática del repositorio local, documentación, dependencias declaradas y scripts SQL. No se alteró ni consultó la base de datos. No se ejecutó la aplicación ni una suite de pruebas.

## Resumen ejecutivo

El repositorio contiene una aplicación académica de escritorio en Python/Tkinter con PostgreSQL y SQL directo mediante `psycopg2`. Hay flujos implementados para usuarios, clientes, productos, ventas/facturas, caja, abonos, reportes y configuración; la existencia del código no acredita que estén terminados o funcionen en una instalación limpia. No se encontró API, frontend web, backend modular, cliente móvil, ORM, migraciones versionadas ni soporte multiempresa/sucursal.

La arquitectura SaaS objetivo requiere construir una nueva plataforma Vue 3 + TypeScript → FastAPI → PostgreSQL, y migrar de forma controlada los datos y reglas de negocio útiles. La aplicación Tkinter se reemplaza; Flutter se deja para una etapa posterior. VITA INTELLIGENCE y cualquier integración de IA quedan fuera del alcance.

Antes de cualquier uso con datos reales deben resolverse, como mínimo, credenciales publicadas, contraseñas en texto plano, falta de aislamiento multiempresa y consistencia transaccional de pagos/ventas/inventario. La estructura y flujos de la aplicación heredada son una referencia funcional, no una base segura para exposición a internet.

## 1. Estado actual del proyecto

- Repositorio Git: rama `main`, commit observado `29910ee` (`Initial project upload`), con seguimiento de `origin/main`.
- En la inspección inicial del encargo había diez archivos/documentos sin seguimiento (`AGENTS.md`, `README.md`, `CHANGELOG.md` y documentos bajo `docs/`); no eran parte del commit remoto observado. El informe y el diagrama de esta auditoría también son archivos nuevos.
- Aplicación de escritorio iniciada desde `main.py`, que construye el formulario de inicio de sesión.
- Persistencia acoplada a módulos Python que ejecutan SQL directamente con conexiones `psycopg2`.
- Hay documentos de diseño, requisitos y manual heredados, pero contienen descripciones de esquema/versiones anteriores y deben tratarse como material de referencia, no como prueba del comportamiento actual.
- La auditoría es estática. No se verificó comportamiento de UI, conexión real, estado de datos, instalación limpia, restauración, permisos de la base ni exactitud de reportes.

## 2. Tecnologías identificadas

| Área | Evidencia en el repositorio | Evaluación |
|---|---|---|
| Lenguaje/runtime | Archivos `.py`; `requirements.txt` declara Python 3.10+ | El entorno local intentado informó Python 3.14.0, pero el virtualenv no resolvió correctamente sus bibliotecas estándar y `pip freeze` falló por un componente interno ausente. No se puede certificar el runtime o paquetes realmente instalados. |
| Interfaz | Tkinter y `ttk` en `Formularios/` | Aplicación de escritorio; no apta como interfaz SaaS web. |
| PostgreSQL | `psycopg2-binary>=2.9.0`; SQL parametrizado frecuente | Conexión directa desde la aplicación de escritorio. |
| Imágenes | `Pillow>=10.0.0` | Usado para logos/recursos gráficos. |
| Exportación PDF/Excel | `reportlab>=4.0.0`, `openpyxl>=3.1.0` | Hay funciones de exportación; no se validó su salida en ejecución. |
| Gráficos | `matplotlib>=3.7.0` | Uso de backend TkAgg en dashboard/reportes. |
| Control de versiones | Git, rama `main` y remoto configurado | Hay estado local sin seguimiento; esta auditoría no hace commit ni push. |
| Tecnologías objetivo aún ausentes | Vue 3, TypeScript, FastAPI, SQLAlchemy 2, Alembic, Pydantic, JWT, Argon2, Docker | No se hallaron manifiestos ni código de implementación de esas tecnologías. |
| Móvil | No hay cliente móvil | Flutter está previsto para una fase posterior, no para esta migración inicial. |

Las versiones de dependencias Python son límites mínimos, no fijaciones reproducibles. No se encontraron lockfiles ni archivos de configuración de pruebas/build web/móvil.

## 3. Estructura actual

```text
.
├── Conexion/                  # Conexión PostgreSQL
├── Formularios/               # Pantallas Tkinter
├── Imagenes/                  # Logos e imágenes de UI
├── Modulo/                    # Reglas de negocio y SQL directo
├── Util/                      # Configuración, validaciones, exportación y utilidades
├── sql/                        # DDL, datos demo y migraciones manuales
├── docs/                       # Manuales y documentación heredada
├── main.py                     # Entrada de la aplicación
├── ejecutar_consulta.py        # Ejecutor de consultas SELECT
├── ejecutar_migracion_abono_factura.py
├── requirements.txt
└── config.json
```

No hay `backend/`, `web/`, `mobile/`, `infrastructure/`, `scripts/` con una organización de despliegue, `pyproject.toml`, `package.json`, `pubspec.yaml`, `Dockerfile`, Compose, Alembic ni directorio de pruebas identificados en los archivos rastreados revisados. Existe `.venv/` local, ignorado por Git, pero el intento de consultar sus paquetes falló.

## 4. Módulos existentes y nivel de evidencia

“Código observado” indica que se encontraron rutas/métodos relacionados; no significa módulo terminado, aceptado por negocio ni probado.

| Área | Evidencia observada | Estado verificable |
|---|---|---|
| Acceso y usuarios | `Formularios/formulario_login.py`, `Modulo/Login.py`, `formulario_usuarios.py`, `Modulo/Usuarios.py` | Login y operaciones CRUD/cambio de contraseña existen en código. Seguridad inaceptable para producción por texto plano; permisos basados en rol local. |
| Clientes | `formulario_clientes.py`, `Modulo/Clientes.py` | Alta, actualización, búsqueda, listado, eliminación y consulta de compras por rango existen en código. Sin pruebas de ejecución. |
| Productos | `formulario_productos.py`, `Modulo/Productos.py` | CRUD, consulta e ingreso de stock existen. Se observan compatibilidades para columnas opcionales. |
| Inventario | `formulario_inventario.py`; formulario usa datos de productos | Consulta/ajuste de stock observable. El método de ingreso incrementa `producto.stock`; no se encontró escritura del historial en tabla `inventario` desde la aplicación, así que no se acredita un Kardex funcional. |
| Ventas/POS | `formulario_ventas.py`, `Modulo/Ventas.py` | Cesta/registro de pedido y líneas de factura en código. Hay riesgos de atomicidad y concurrencia descritos abajo. |
| Facturas/pagos | `formulario_facturas.py`, `Modulo/Facturas.py` | Crear, listar, pagar, anular, abonar y adjuntar ruta de comprobante existen parcialmente en código. El flujo de pago y caja no es una transacción única. No se encontró integración de factura electrónica/SRI. |
| Abonos/cuentas por cobrar | `Modulo/Abonos.py` y acciones del formulario de facturas | Registro y cálculo de saldo por factura si existe la columna correspondiente; conserva también un flujo de abonos sin factura. Requiere revisión de estados y consistencia. |
| Caja | `formulario_caja.py`, `Modulo/Caja.py` | Apertura/cierre, movimientos e historial existen en código. Falta verificar concurrencia y consistencia; aparecen IDs predeterminados cuando falta usuario. |
| Reportes/dashboard | `Modulo/Reportes.py`, `formulario_reportes.py`, menú | Consultas agregadas, ranking/stock, reporte diario, exportaciones y gráficos tienen implementaciones. Errores en varias consultas se ocultan/retornan datos vacíos; exactitud no verificada. |
| Configuración | `formulario_config.py`, `Modulo/Config.py`, `Util/config_app.py` | Configuración local JSON y datos de comercio disponibles. No es configuración multiempresa SaaS. |
| Auditoría de eventos | `Modulo/Eventos.py`, tabla `auditoria` | Inserta eventos, pero abre una conexión/transacción aparte; el registro puede fallar sin revertir la operación comercial. |
| Respaldos/restauración | `Modulo/Respaldo.py` | Funciones escritas con `pg_dump`/`psql`, pero llaman `ConexionDB.obtener_parametros()`, método que no aparece en `ConexionDB`; el flujo tiene un defecto estático y no se verificó. Restauración ejecuta SQL con `--clean`, por lo que tiene capacidad destructiva. |
| Empresas/sucursales | Sin modelos, tablas o pantallas observadas | No implementado en el repositorio revisado. |
| Roles/permisos granulares | Rol textual y condicionales en módulos/UI | No hay catálogo/ACL central observado; control no apto como autorización API. |
| Proveedores/categorías/compras/gastos/CxP/suscripciones | Sin módulos/tablas funcionales observadas | No implementados como dominios separados. `producto.proveedor` es solo texto opcional, no gestión de proveedores. |

## 5. Base de datos y relaciones observadas

La definición principal inspeccionada es `sql/01_crear_tablas.sql`, que crea `vita_manager_bd`. Declara diez entidades principales:

- `factura.id_cliente → cliente.id_cliente` y `factura.id_usuario → usuario.id_usuario`.
- `venta.id_factura → factura.id_factura` y `venta.id_producto → producto.id_producto`.
- `abono.id_factura → factura.id_factura`, `abono.id_cliente → cliente.id_cliente`, `abono.id_usuario → usuario.id_usuario`.
- `inventario.id_producto → producto.id_producto`, `inventario.id_usuario → usuario.id_usuario`.
- `caja.id_usuario → usuario.id_usuario`.
- `movimiento_caja.id_caja → caja.id_caja`, `movimiento_caja.id_usuario → usuario.id_usuario`.
- `auditoria.id_usuario → usuario.id_usuario`.

`producto` contiene marca, precio y stock; no hay empresa, sucursal, bodega, proveedor normalizado ni categoría en el DDL principal. El stock se mantiene como saldo en `producto`; aunque existe tabla `inventario`, no se observó su uso en los métodos de negocio revisados. Varias columnas monetarias son `DECIMAL` en SQL, pero el código convierte montos/precios a `float` y usa `round`, con posible pérdida de precisión.

No se inspeccionó una instancia PostgreSQL. El estado real de tablas, restricciones, datos, índices y migraciones aplicadas es desconocido.

## 6. Problemas detectados

### Seguridad — críticos antes de exposición pública

1. Credencial de PostgreSQL incrustada tanto en `Conexion/conexion_bd.py` como en `sql/setup_completo.bat`; ambos archivos se incluyeron en el commit inicial enviado al repositorio remoto. Debe considerarse expuesta y rotarse. Un commit que la quite del tip no la elimina del historial remoto ni de clones.
2. `Modulo/Login.py` compara contraseña recibida directamente con `usuario.password`; `Modulo/Usuarios.py` inserta/actualiza ese valor. El DDL usa una columna `password`, y SQL/documentación incluyen usuarios/contraseñas iniciales de demo/sistema. No se encontró hashing. Migrar a Argon2 y retirar/rotar accesos heredados antes de uso real.
3. No hay API ni frontera de autorización de servidor. Los roles se normalizan y comparan en lógica de escritorio; un cliente web no puede considerarse autorizado por ocultar botones.
4. `ejecutar_consulta.py` acepta SQL como cadena, solo documenta que debería ser `SELECT` y no impone una política de solo lectura en PostgreSQL. No exponerlo como servicio.

### Integridad y operación

5. `Ventas.registrar_pedido_completo` crea/commitea la factura mediante otra conexión y después crea detalles y descuenta stock en una segunda transacción. Un fallo puede dejar factura huérfana; errores de stock intentan borrar la cabecera con otra secuencia.
6. Lectura de stock seguida de decremento no usa locking ni `UPDATE ... WHERE stock >= cantidad` atómico. Solicitudes concurrentes pueden vender más unidades que las disponibles.
7. `Facturas.marcar_pagada` registra movimiento de caja primero y actualiza la factura en otra conexión. Un fallo entre pasos deja caja y factura desincronizadas. Abonos también guardan el abono y luego registran caja por separado; el resultado de `registrar_movimiento` se ignora.
8. `Caja.abrir_caja` comprueba existencia abierta antes de insertar, sin restricción única visible por fecha/empresa ni bloqueo; llamadas concurrentes pueden abrir más de una.
9. Códigos de factura/abono se generan con `MAX(...) + 1`, susceptible a colisiones bajo concurrencia; no se observó estrategia de retry/constraint como mecanismo de asignación.
10. El registro de evento se confirma en su propia conexión, fuera de la transacción de la acción; auditoría puede faltar aunque el negocio se confirme o viceversa.
11. Anulación de factura cambia el estado, pero su docstring declara que no devuelve dinero automáticamente; las devoluciones parciales alteran o borran renglones de venta. Requiere modelo explícito de devoluciones/notas de crédito y trazabilidad antes de uso contable.
12. El stock puede modificarse directamente desde producto y mediante ventas; no queda una fuente única de movimientos/Kardex.

### Arquitectura, consistencia y defectos de instalación

13. UI, validación, lógica de negocio y persistencia están acopladas. La conexión abre una sesión por operación y errores se imprimen, se silencian o se convierten en `None`/listas vacías; no existe manejo uniforme ni observabilidad.
14. Helpers consultan `information_schema` y hacen fallback de nombres de columnas con `except` amplios; esto oculta divergencias de esquema y hace el comportamiento dependiente de migraciones manuales.
15. Hay nombres alternativos incompatibles (`id_factura/factura_id`, `id_cliente/cliente_id`, `id_usuario/vendedor_id`, `codigo/codigo_comprobante`, `tipo_movimiento/tipo`, entre otros). `sql/SCRIPTS_EXACTOS_PROYECTO.md` documenta tablas plurales que difieren del DDL principal singular.
16. Inconsistencia concreta de instalación: `sql/setup_completo.bat` y `sql/README.md` mencionan `05_usuarios_sistema.sql`, pero el archivo presente es `sql/04_usuarios_sistema.sql`. El `.bat` también ignora errores en migraciones y silencia stderr, pudiendo continuar con esquema parcial.
17. `Modulo/Respaldo.py` requiere `ConexionDB.obtener_parametros()`, que no está definido en `Conexion/conexion_bd.py`; las funciones de respaldo fallarán antes de invocar `pg_dump`/`psql`.
18. No se encontró una suite de tests. Tampoco manifiestos frontend, CI, configuración Docker, lint/type-check o migraciones Alembic.
19. Documentación heredada está desfasada entre sí (ej. rutas/nombres de archivos y nombres de tablas). Los documentos de planificación agregados localmente antes de esta auditoría todavía hablan de React/Expo; contradicen la decisión más reciente Vue 3/Flutter posterior y deberán reconciliarse tras aprobar el plan.

### Riesgos SaaS nuevos

20. No hay tenant (`empresa_id`) ni sucursal en tablas ni filtros en consultas. Si se habilita multiempresa sin diseñar aislamiento desde el comienzo, existe riesgo de fuga/mezcla de información entre comercios.
21. Falta definir onboarding, plan/suscripción, límites, facturación de SaaS, dominios, backups por tenant, retención, auditoría y soporte de despliegue accesible desde internet.
22. No se encontraron controles de API contra CSRF/CORS mal configurado, fuerza bruta, abuso de endpoints, exposición de tokens, enumeración de recursos o abuso de exportaciones; aplican al backend/web futuros y quedan por diseñar.

## 7. Componentes reutilizables

- Requisitos del dominio y vocabulario en español presentes en pantallas, manuales y documentos: útiles para entrevistas y aceptación, no como especificación vigente sin revisión.
- Flujos funcionales visibles para clientes, productos, caja, ventas/facturas, abonos, dashboard y reportes: reutilizables como referencia de proceso y criterios, después de validar con el negocio.
- Modelo conceptual y relaciones básicas de cliente-producto-venta-factura-caja: reutilizables como entrada de diseño/migración, no necesariamente como esquema final.
- Consultas y reglas de reporte: reutilizables como referencia cuando se verifique su semántica, filtros, estados y cifras con datos controlados.
- Recursos gráficos `Imagenes/` y nombres de módulos/pantallas: pueden reutilizarse si cumplen calidad/licencia/accesibilidad en la nueva interfaz.
- Scripts de exportación PDF/Excel: lógica de presentación podría adaptarse a servicios backend tras revisar fórmulas, datos sensibles y pruebas.

No reutilizar directamente credenciales, hashes inexistentes, reglas de autorización local, acceso SQL desde UI, generación de códigos con `MAX+1` ni el modelo de stock actual como implementación SaaS.

## 8. Componentes que deben reconstruirse

- Toda interfaz Tkinter como frontend Vue 3 + TypeScript con navegación web, formularios accesibles y manejo de sesión seguro.
- Persistencia: extraer dominio de SQL actual y construir FastAPI con routers, schemas Pydantic, servicios, repositorios y permisos.
- Modelado de datos SaaS: empresas, sucursales, roles/permisos, auditoría y propiedad/alcance de cada entidad, con estrategia de aislamiento tenant explícita y aplicada en cada consulta.
- Autenticación: contraseñas Argon2, JWT con ciclo de vida definido, recuperación, bloqueo/rate limit y sesiones revocables.
- Migraciones de esquema a Alembic; no convertir los scripts SQL existentes directamente en migraciones sin reconstruir el historial real y revisar estado de cada instalación.
- Operaciones de venta, pago, caja, devolución e inventario como transacciones atómicas con concurrencia, idempotencia y trazabilidad.
- Kardex como libro de movimientos inmutable/ajustable mediante movimientos reversos; abastecimiento, compras, proveedores, gastos, CxP y suscripciones como módulos aún ausentes.
- Configuración/secretos, backups y despliegue para servidor, observabilidad, pruebas y pipeline de publicación.

## 9. Propuesta de arquitectura

Monolito modular: Vue web consume la API REST FastAPI por HTTPS; FastAPI es el único acceso de aplicación a PostgreSQL. Backend organizado en `routers/`, `schemas/`, `models/`, `repositories/`, `services/`, `permissions/` y pruebas. SQLAlchemy 2 para persistencia, Alembic para migraciones, Pydantic para contratos, JWT/Argon2 para identidad. Docker se incorpora cuando el entorno de desarrollo/despliegue esté acordado. Flutter se difiere; no se instala ni diseña como cliente de esta primera etapa. No incorporar IA.

Para SaaS, cada request autenticado debe resolver el tenant/sucursal autorizado desde contexto confiable del servidor y verificarlo en cada lectura/escritura. No aceptar un `empresa_id` del cliente como prueba de permiso. Evaluar aislamiento por `empresa_id` + filtros obligatorios, PostgreSQL Row-Level Security, esquema/base por tenant u otra estrategia con sus costes operativos; elegir y documentar antes de crear tablas. El diseño debe prevenir consultas sin tenant scope y auditar cambios sensibles.

## 10. Plan de migración

1. **Asegurar y preservar:** rotar credencial publicada, retirar secretos del código activo y planificar limpieza coordinada de historial/clones; no restaurar una copia heredada expuesta. Crear copia de respaldo de origen bajo acceso controlado antes de cualquier cambio de datos.
2. **Descubrir base instalada:** con autorización, inspeccionar catálogo/datos anonimizados, `pg_dump --schema-only`, conteos, constraints y migraciones realmente aplicadas. No ejecutar los scripts actuales automáticamente.
3. **Acordar dominio SaaS:** definir empresa/sucursal, permisos, catálogo, compras, Kardex, estados de venta/pago/devolución y política de datos antes de diseñar esquema.
4. **Definir estrategia de tenancy y diseño objetivo:** decisiones ADR, modelo relacional normalizado, `NUMERIC`/Decimal, auditoría, índices, claves únicas por tenant y control de concurrencia.
5. **Crear plataforma vacía y segura:** FastAPI, SQLAlchemy 2, Pydantic, Alembic, configuración externa, logging, health checks, pruebas, Docker según necesidad y pipeline; añadir frontend Vue separado.
6. **Migrar identidad/tenants:** alta de empresa y sucursal, cuentas nuevas con Argon2/JWT y permisos backend; mapear usuarios existentes sin transportar contraseñas en claro como credenciales válidas.
7. **Migrar maestros:** clientes y productos, deduplicar/validar, enlazar cada registro al comercio/sucursal; proveedores/categorías según decisiones.
8. **Migrar inventario y documentos comerciales:** importar saldos iniciales como movimientos auditables; mapear ventas/facturas/abonos/caja; resolver inconsistencias; verificar totales y referencias con conciliaciones.
9. **Entregar módulos por flujo vertical:** primero auth/empresa/roles, luego maestros, inventario/compras, ventas/caja/pagos y después reportes/planes. Cada fase con pruebas y aceptación explícita.
10. **Corte y operación:** ensayar migración/restauración, doble conciliación, monitoreo, despliegue TLS, backups probados y reversión; retirar Tkinter solo tras aceptación y ventana de transición.

La base original no se modifica durante la auditoría. Cualquier extracción/transformación se hará sobre copia, con aprobación y plan de reversión.

## 11. Orden recomendado de desarrollo

1. Remediación de secretos y decisión sobre historial expuesto.
2. Auditoría completa de esquema/datos instalada y definición multiempresa/sucursal/roles.
3. ADR y diseño de modelo, migración, estados y reglas de integridad; fijación de versiones compatibles.
4. Esqueleto API, configuración segura, logging, pruebas, Alembic, pipeline y entorno local reproducible.
5. Autenticación, empresas/sucursales, roles y permisos.
6. Clientes, productos, categorías y proveedores.
7. Inventario/Kardex y compras.
8. Ventas, facturas internas, pagos, caja, devoluciones y cuentas por cobrar.
9. Gastos, cuentas por pagar, reportes, dashboard y configuración.
10. Planes/suscripciones SaaS, límites, administración y operación.
11. Endurecimiento, auditoría de seguridad, pruebas de carga/aislamiento, backups y despliegue.
12. Flutter solo en una fase posterior con API estable y contratos compartidos.

## Límites de la auditoría y pruebas

- Se inspeccionó código fuente, archivos SQL, requisitos y documentación mediante lectura/búsqueda estática. No se ejecutó ninguna prueba automatizada ni la aplicación.
- No se encontró suite de pruebas en el inventario revisado.
- No se abrió conexión a PostgreSQL; el esquema real y los datos existentes no son verificables con este informe.
- No se validaron resultados contables, exportaciones, backups, permisos en runtime, dependencias instaladas ni despliegue.
- La inspección del virtualenv reportó Python 3.14.0, falló al resolver su ubicación de librerías y `pip freeze` terminó por un módulo interno faltante. Los paquetes instalados son desconocidos.
- La clasificación de funcionalidad se limita a código localizado; errores de ejecución y cobertura real quedan pendientes.

## Archivos generados

- `docs/auditoria/INFORME_AUDITORIA.md` — este informe.
- `docs/auditoria/arquitectura_objetivo.mmd` — diagrama Mermaid de arquitectura inicial propuesta.

## Aprobación requerida

La siguiente fase recomendada es remediar el secreto publicado y completar la inspección de la base instalada sobre una copia controlada. No se debe iniciar la implementación comercial ni desplegar el legado a internet hasta aprobar el diseño multiempresa, el plan de datos y la remediación de seguridad.
