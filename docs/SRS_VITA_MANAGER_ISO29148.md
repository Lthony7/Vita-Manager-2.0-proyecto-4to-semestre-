# Especificación de Requisitos de Software (SRS)
> **SRS del sistema de escritorio legado.** Sus requisitos describen la versión Tkinter y no acreditan funciones de VITA MANAGER 2.0 web. Consulte la matriz vigente en [docs/02_REQUISITOS/REQUISITOS.md](02_REQUISITOS/REQUISITOS.md).
## VITA MANAGER – Sistema de Gestión

**Norma de referencia:** ISO/IEC/IEEE 29148:2018 (Systems and software engineering — Life cycle processes — Requirements engineering)  
**Versión:** 1.0  
**Fecha:** Febrero 2026

---

## 1. Introducción

### 1.1 Propósito del documento

Este documento describe los requisitos del sistema **VITA MANAGER**, una aplicación de escritorio para la gestión de ventas, inventario, clientes, facturación y usuarios en un contexto de negocio (p. ej. distribución o retail de productos lácteos). Está dirigido a desarrolladores, analistas, stakeholders y equipo de calidad como referencia única de lo que el sistema debe hacer y cumplir.

### 1.2 Alcance del producto

- **Nombre del sistema:** VITA MANAGER  
- **Tipo:** Aplicación de escritorio (cliente grueso).  
- **Alcance:** Gestión de usuarios (login y roles), clientes, productos, ventas, facturas (cabecera y detalle), inventario, reportes y configuración. El sistema se conecta a una base de datos PostgreSQL; no incluye el despliegue del servidor de BD ni la infraestructura de red.

### 1.3 Definiciones, acrónimos y abreviaturas

| Término | Definición |
|--------|------------|
| SRS | Software Requirements Specification (Especificación de Requisitos de Software) |
| RF | Requisito funcional |
| RNF | Requisito no funcional |
| BD | Base de datos |
| GUI | Interfaz gráfica de usuario |
| CRUD | Create, Read, Update, Delete |
| FAC | Prefijo de código de factura (ej. FAC-2026-0001) |

### 1.4 Referencias

- ISO/IEC/IEEE 29148:2018 — *Systems and software engineering — Life cycle processes — Requirements engineering*.
- Documentación interna: `sql/README.md`, `sql/SCRIPTS_EXACTOS_PROYECTO.md`, `docs/SUGERENCIAS_FACTURAS_DEVOLUCIONES.md`.

---

## 2. Descripción general

### 2.1 Perspectiva del producto

VITA MANAGER es un sistema monolítico de escritorio que:

- Se ejecuta en un equipo con Windows (u otro SO con soporte para Python y Tkinter).
- Utiliza **Python 3** con **Tkinter** para la interfaz y **psycopg2** para conectarse a **PostgreSQL**.
- Soporta varios roles de usuario (Administrador, Vendedor, Bodega) con permisos diferenciados por pantalla y acción.
- No incluye capa web ni API externa; la instalación y el uso son locales.

### 2.2 Funciones principales del sistema

| Función | Descripción breve |
|--------|--------------------|
| Autenticación | Login por usuario y contraseña; sesión con rol y datos del usuario. |
| Gestión de usuarios | CRUD de usuarios y asignación de rol (solo Administrador). |
| Gestión de clientes | CRUD de clientes (cédula, nombres, apellidos, teléfono, dirección); búsqueda/filtro. |
| Gestión de productos | CRUD de productos (marca, stock, precio); listado para ventas e inventario. |
| Ventas | Registro de ventas por cliente y productos; asociación a factura y vendedor. |
| Facturación | Creación de factura (código único FAC-AAAA-NNNN), estados (pendiente_pago, pagado, anulada), método de pago, comprobante/voucher. |
| Inventario | Consulta de stock; ingreso de stock (Bodega/Administrador); alerta por stock bajo (umbral configurable). |
| Reportes | Dashboard (estadísticas del día, facturas pendientes, clientes, productos, stock bajo); reportes por fecha; productos más vendidos; clientes frecuentes; facturas por vendedor (“Mis ventas”). |
| Configuración | Umbral de stock bajo; cambio de contraseña del usuario actual; exportación de respaldo (clientes, productos, facturas) a JSON. |

### 2.3 Usuarios y características

| Clase de usuario | Características |
|------------------|-----------------|
| **Administrador** | Acceso a todas las funciones: Inicio, Usuarios, Clientes, Productos, Ventas, Facturas, Reportes, Inventario, Config. Puede crear/editar/eliminar usuarios y clientes; gestionar inventario; anular facturas; exportar respaldo. |
| **Vendedor** | Inicio, Clientes, Productos, Ventas, Facturas, Reportes. No accede a Usuarios ni Inventario ni Config. Puede ver “Mis ventas” (facturas asociadas a su usuario). No puede eliminar clientes. |
| **Bodega** | Inicio, Inventario, Reportes. Enfocado en stock y reportes; no ventas ni facturas ni usuarios. |

### 2.4 Restricciones generales

- Dependencia de PostgreSQL instalado y accesible (host, puerto, usuario, contraseña y base de datos configurados en código/conexión).
- Contraseñas almacenadas en texto plano en la BD (el documento y el código indican que en producción debería usarse hash, p. ej. bcrypt).
- Interfaz solo en español.
- Entorno de ejecución: Python 3.10+ con las dependencias listadas en `requirements.txt`.

---

## 3. Requisitos específicos

### 3.1 Requisitos funcionales

#### 3.1.1 Autenticación y sesión

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RF-01 | El sistema permitirá autenticar al usuario mediante nombre de usuario y contraseña contra la tabla `usuarios`. | Alta |
| RF-02 | Tras un login válido, el sistema mostrará el menú principal y restringirá las opciones del menú según el rol (Administrador, Vendedor, Bodega). | Alta |
| RF-03 | El sistema mantendrá en sesión el identificador del usuario, nombre completo y rol para usarlos en facturas (vendedor), reportes “Mis ventas” y cambio de contraseña. | Alta |

#### 3.1.2 Gestión de usuarios

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RF-04 | Solo el rol Administrador podrá acceder al módulo de gestión de usuarios (listar, crear, actualizar, eliminar). | Alta |
| RF-05 | El sistema permitirá crear usuarios con: username, contraseña, rol (Administrador, Vendedor, Bodega), nombres y apellidos. | Alta |
| RF-06 | El sistema permitirá actualizar username y rol de un usuario existente (solo Administrador). | Media |
| RF-07 | El sistema permitirá eliminar un usuario (solo Administrador). | Media |
| RF-08 | El usuario autenticado podrá cambiar su propia contraseña indicando contraseña actual y nueva (módulo Config.). | Alta |

#### 3.1.3 Gestión de clientes

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RF-09 | El sistema permitirá listar clientes con id, cédula, nombres, apellidos, teléfono y dirección. | Alta |
| RF-10 | El sistema permitirá crear un cliente con cédula, nombres y apellidos obligatorios; teléfono y dirección opcionales. | Alta |
| RF-11 | El sistema permitirá actualizar los datos de un cliente existente (cédula, nombres, apellidos, teléfono, dirección). | Alta |
| RF-12 | Solo el rol Administrador podrá eliminar un cliente; el sistema mostrará un mensaje de permiso denegado a otros roles. | Alta |
| RF-13 | El sistema permitirá filtrar/buscar clientes por ID o por nombre (parcial). | Media |

#### 3.1.4 Gestión de productos

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RF-14 | El sistema permitirá listar productos con id, marca, stock y precio. | Alta |
| RF-15 | El sistema permitirá crear, actualizar y eliminar productos (marca, stock, precio). La creación/edición/eliminación estará restringida según rol (p. ej. no permitir a Vendedor agregar productos). | Alta |
| RF-16 | El sistema descontará automáticamente el stock al registrar una venta y no permitirá vender más unidades de las disponibles. | Alta |
| RF-17 | El sistema permitirá registrar ingreso de stock (aumentar cantidad) para un producto (rol Bodega/Administrador). | Alta |

#### 3.1.5 Ventas y facturación

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RF-18 | El sistema permitirá registrar una venta asociada a un cliente y uno o más productos (cantidad y total por línea). | Alta |
| RF-19 | El sistema podrá asociar una o más ventas a una factura (cabecera) con código único formato FAC-AAAA-NNNN. | Alta |
| RF-20 | El sistema permitirá crear una factura con cliente, total y opcionalmente vendedor (usuario en sesión). | Alta |
| RF-21 | El sistema permitirá marcar una factura como pagada e indicar método de pago y ruta de comprobante/voucher. | Alta |
| RF-22 | Solo el Administrador podrá anular una factura (estado 'anulada'). | Alta |
| RF-23 | El sistema listará facturas con filtros por estado y permitirá consultar detalle de factura y ventas asociadas. | Media |

#### 3.1.6 Inventario y alertas

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RF-24 | El sistema mostrará el estado del inventario (productos y stock) y permitirá registrar ingresos de stock. | Alta |
| RF-25 | El sistema considerará un umbral de stock bajo configurable (p. ej. en config.json) y destacará o reportará los productos por debajo de ese umbral (p. ej. en dashboard y reportes). | Media |

#### 3.1.7 Reportes

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RF-26 | El sistema mostrará en la pantalla de inicio (dashboard) estadísticas: ventas del día, facturas pendientes, total clientes, total productos, productos con stock bajo. | Alta |
| RF-27 | El sistema permitirá generar reportes de ventas por fecha, productos más vendidos y clientes frecuentes. | Media |
| RF-28 | Para el rol Vendedor, el sistema ofrecerá un reporte “Mis ventas” con las facturas asociadas al usuario en sesión. | Media |
| RF-29 | El sistema podrá representar gráficamente (p. ej. gráfico de barras) los productos más vendidos en la pantalla de reportes. | Baja |

#### 3.1.8 Configuración y respaldo

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RF-30 | El sistema permitirá configurar y guardar el umbral de stock bajo (valor numérico) de forma persistente (p. ej. config.json). | Media |
| RF-31 | El sistema permitirá exportar un respaldo en JSON con datos de clientes, productos y facturas (con marca temporal). | Media |

### 3.2 Requisitos no funcionales

#### 3.2.1 Rendimiento

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RNF-01 | Las pantallas principales (listados de clientes, productos, facturas) deberían cargar en un tiempo aceptable para conjuntos de datos del orden de miles de registros (objetivo indicativo: respuesta < 3 s en entorno local). | Media |
| RNF-02 | La conexión a la base de datos se reutilizará por operación (conexión/cierre por transacción) sin mantener un pool persistente en la implementación actual. | Baja |

#### 3.2.2 Seguridad

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RNF-03 | El acceso a funcionalidades sensibles (usuarios, eliminación de clientes, anulación de facturas) se restringirá por rol en la interfaz y, donde corresponda, en la lógica del servidor de aplicación (módulos de negocio). | Alta |
| RNF-04 | Las contraseñas se almacenan en la BD; se recomienda (requisito de evolución) el uso de almacenamiento hasheado (p. ej. bcrypt) en entorno de producción. | Media |

#### 3.2.3 Usabilidad

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RNF-05 | La interfaz será en español y utilizará etiquetas y mensajes comprensibles para el usuario final. | Alta |
| RNF-06 | Los mensajes de error o validación (campos obligatorios, permisos insuficientes) se mostrarán al usuario de forma clara (p. ej. ventanas de mensaje). | Alta |
| RNF-07 | El menú lateral (sidebar) mostrará solo las opciones permitidas para el rol del usuario. | Alta |

#### 3.2.4 Mantenibilidad y portabilidad

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RNF-08 | El sistema estará implementado en Python 3.10+ con estructura modular (Conexión, Modulo, Formularios, Util) para facilitar mantenimiento y pruebas. | Media |
| RNF-09 | La base de datos será PostgreSQL; los esquemas y migraciones se documentarán en scripts SQL versionados (orden de ejecución documentado). | Media |
| RNF-10 | Las dependencias externas quedarán declaradas en un archivo de requisitos (requirements.txt) con versiones mínimas indicadas. | Media |

#### 3.2.5 Fiabilidad

| Id | Requisito | Prioridad |
|----|-----------|-----------|
| RNF-11 | En caso de fallo de conexión a la BD, el sistema no debería terminar abruptamente; se mostrará un mensaje o se devolverá un valor que permita informar al usuario o degradar la función de forma controlada. | Media |

---

## 4. Análisis de viabilidad técnica

### 4.1 Viabilidad técnica

| Aspecto | Valoración | Comentario |
|--------|------------|------------|
| **Tecnología** | Viable | Python, Tkinter y PostgreSQL son tecnologías maduras y ampliamente usadas; el stack está alineado con el alcance de una aplicación de escritorio con BD relacional. |
| **Rendimiento** | Viable | Para volúmenes típicos de negocio pequeño/mediano (miles de registros), PostgreSQL y consultas SQL directas son suficientes. No se exigen tiempos críticos en milisegundos. |
| **Seguridad** | Parcial | Control de acceso por roles está implementado. La contraseña en texto plano es un riesgo conocido; la migración a hash es factible sin cambiar el modelo de datos (solo el contenido del campo y la lógica de login). |
| **Integración** | Viable | La única integración externa es con PostgreSQL; psycopg2 es estable. No hay requisitos de integración con ERPs o servicios externos en el alcance actual. |
| **Despliegue** | Viable | Entorno local; requiere Python y PostgreSQL instalados. Empaquetado con PyInstaller o similar es posible para distribución sin instalar Python en cada equipo. |
| **Mantenimiento** | Viable | Código modular y documentación SQL permiten evolución y correcciones. No hay dependencias propietarias críticas. |

### 4.2 Riesgos técnicos y mitigación

| Riesgo | Probabilidad | Impacto | Mitigación |
|--------|--------------|---------|------------|
| Cambio de versión de PostgreSQL o de psycopg2 | Baja | Medio | Fijar versiones en requirements y probar en entorno equivalente a producción. |
| Contraseñas en claro | Alta (si se expone la BD) | Alto | Implementar hash (bcrypt) y migración de datos en una iteración prioritaria. |
| Crecimiento de datos y lentitud de listados | Media | Medio | Índices ya definidos en scripts SQL; en el futuro valorar paginación o filtros adicionales. |

---

## 5. Metodología de desarrollo: justificación Ágil

### 5.1 Metodología recomendada: Ágil (Scrum/ Kanban adaptado)

Se recomienda una **metodología Ágil** (p. ej. Scrum o Kanban adaptado al tamaño del equipo) por las siguientes razones basadas en el producto y el contexto del proyecto:

1. **Alcance susceptible a cambios**  
   Los requisitos de gestión (clientes, productos, ventas, facturas, reportes) suelen refinarse con el uso real. La priorización por valor y la entrega en incrementos permiten ajustar funcionalidad sin reescribir un contrato de requisitos cerrado.

2. **Entrega temprana de valor**  
   Con Ágil se pueden entregar primero login + clientes + productos + ventas básicas, y luego facturación, reportes y configuración. El usuario puede usar y validar cada incremento.

3. **Tamaño del sistema y equipo**  
   VITA MANAGER es un sistema acotado (una aplicación de escritorio, una BD, pocos módulos). Un equipo pequeño (1–3 personas) se beneficia de iteraciones cortas (1–2 semanas), backlog priorizado y reuniones ligeras (daily, revisión, retrospectiva) sin overhead de procesos pesados.

4. **Calidad y deuda técnica**  
   En el código actual ya existen roles, validaciones y módulos separados. Las prácticas ágiles (tests en cada iteración, refactor cuando se toca un módulo, definición de “hecho” con criterios de aceptación) ayudan a mantener y mejorar la calidad sin un phase “grande” de pruebas al final.

5. **Trazabilidad requisitos–código**  
   Los requisitos funcionales y no funcionales de este SRS pueden convertirse en ítems del backlog (historias de usuario o tareas técnicas). Cada ítem puede referenciar un RF/RNF (p. ej. “Como administrador quiero eliminar un cliente [RF-12]”). Así se mantiene trazabilidad sin burocracia excesiva.

6. **Norma ISO/IEC/IEEE 29148 y Ágil**  
   La norma 29148 se centra en requisitos y en ciclos de vida; no prescribe un modelo en cascada. La práctica de “requisitos como referencia” y “entregas iterativas” es compatible con tener un SRS como documento de referencia y un proceso ágil para implementación y cambios.

### 5.2 Uso de este SRS en un proceso Ágil

- **Product Backlog:** Los RF y RNF de las secciones 3.1 y 3.2 se pueden descomponer en historias de usuario o tareas técnicas.
- **Criterios de aceptación:** Cada historia puede incluir los IDs de requisitos que cumple (RF-xx, RNF-xx).
- **Refinamiento:** Si en una iteración surge un nuevo requisito, se puede documentar aquí (nuevo RF/RNF) y añadirse al backlog, manteniendo el SRS actualizado.
- **Definición de hecho:** Incluir “comportamiento alineado con SRS para los RF/RNF afectados” cuando corresponda.

---

## 6. Resumen y aprobación

Este documento constituye la **Especificación de Requisitos de Software (SRS)** del sistema VITA MANAGER conforme a la estructura y buenas prácticas de ISO/IEC/IEEE 29148. Incluye:

- Alcance y descripción general del producto.
- Requisitos funcionales (RF-01 a RF-31) y no funcionales (RNF-01 a RNF-11).
- Análisis de viabilidad técnica y riesgos.
- Justificación del uso de una metodología Ágil para el desarrollo y mantenimiento del proyecto.

Las futuras versiones del sistema deberían mantener la trazabilidad con este documento y actualizarlo cuando se incorporen nuevos requisitos o se cambie el alcance.

---

*Documento generado a partir del análisis del código actual del proyecto VITA MANAGER (Formularios, Modulo, Conexion, Util, sql).*
