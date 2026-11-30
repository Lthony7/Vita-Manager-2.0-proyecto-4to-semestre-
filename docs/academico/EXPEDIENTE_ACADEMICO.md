# Expediente académico — TraceFlow (antes VITA MANAGER 2.0)

> Documento de apoyo para tutores. Los campos dependientes del contexto institucional o de una investigación de campo están marcados **PENDIENTE DE DEFINIR**; las capacidades del producto se contrastan con el repositorio actual.

## Datos institucionales

- Institución: **PENDIENTE DE DEFINIR**.
- Carrera/asignatura/período académico: **PENDIENTE DE DEFINIR**.
- Autor(es), tutor y fecha de sustentación: **PENDIENTE DE DEFINIR**.

## Planteamiento del problema

El proyecto parte de una aplicación académica de escritorio Tkinter que concentra acceso a PostgreSQL y lógica de gestión comercial en código local. Su auditoría identificó riesgos para una evolución multiempresa y acceso por internet: no hay aislamiento SaaS en el diseño anterior, y la conexión directa/SQL ligado a formularios dificulta aplicar autorización central y escalar clientes web. Este planteamiento es el diagnóstico técnico del repositorio, no el resultado de entrevistas o mediciones de tiendas. Validación del problema con usuarios, población, muestra y datos cuantitativos: **PENDIENTE DE DEFINIR**.

## Justificación

Una arquitectura web modular centraliza reglas y controles en la API, separa la interfaz de la persistencia y permite desplegar mejoras progresivas. El modelo de membresía vincula el usuario con un comercio; el servidor resuelve el tenant y aplica permisos. El valor operativo y económico esperado aún requiere evaluación con usuarios reales.

## Objetivos

### General

Desarrollar progresivamente TraceFlow como plataforma web multiempresa para gestionar operaciones comerciales con reglas centralizadas, seguridad y persistencia íntegra.

### Específicos

1. Inspeccionar el sistema existente y establecer su línea base verificable.
2. Diseñar arquitectura Vue, API FastAPI y PostgreSQL con migraciones.
3. Implementar autenticación y separación de contexto empresarial.
4. Construir módulos comerciales por prioridad y dependencia, con pruebas.
5. Documentar ejecución, calidad, limitaciones y evolución.

## Alcance y limitaciones

Alcance objetivo: identidad y usuarios, empresas/sucursales, permisos, terceros, catálogo, inventario, compras, ventas, facturas/pagos, caja, gastos, cuentas, reportes, dashboard y suscripciones sin pasarela automática.

Estado del código en la entrega revisada: fundamentos backend/frontend, modelos base de identidad, migración inicial, API de autenticación y pantalla web de acceso; las funciones comerciales y gestión de usuarios/empresas no están implementadas. PostgreSQL real y despliegue no han sido comprobados. Flutter y VITA INTELLIGENCE quedan fuera de alcance.

## Metodología

Se planifica un enfoque ágil incremental inspirado en Scrum, adaptado al contexto académico. Se toman del marco el backlog, iteraciones pequeñas, criterios de aceptación y revisión de entregables; no se atribuyen ceremonias no registradas. Integrantes, duración y calendario: **PENDIENTE DE DEFINIR**. El detalle está en [Metodología](../03_METODOLOGIA/METODOLOGIA.md).

## Arquitectura tecnológica

Frontend Vue 3/TypeScript → REST FastAPI/Pydantic → SQLAlchemy 2 → PostgreSQL; Alembic versiona cambios. JWT/Argon2 fundamentan autenticación. La tabla dinámica de tecnologías y su fuente están en [Tecnologías](../05_TECNOLOGIAS/TECNOLOGIAS.md).

```mermaid
flowchart LR
  U[Usuario web] --> FE[Vue 3 + TypeScript]
  FE -->|REST JSON| API[FastAPI]
  API --> SEC[JWT / contexto tenant / permisos]
  API --> ORM[SQLAlchemy 2]
  ORM --> PG[(PostgreSQL)]
  ALEMBIC[Alembic] --> PG
```

## Requisitos

La matriz RF/RNF y su estado están en [Requisitos](../02_REQUISITOS/REQUISITOS.md). Solo se cuentan como implementados los flujos contrastables con el código y pruebas ejecutadas.

## Casos de uso

```mermaid
flowchart LR
  Usuario((Usuario)) --> Login[Iniciar sesión]
  Usuario --> Elegir[Elegir membresía propia]
  Usuario --> Perfil[Consultar perfil y tenant]
  Usuario --> Salir[Cerrar sesión local]
  Admin((Administrador futuro)) -. pendiente .-> Gestion[Administrar empresa, usuarios y roles]
  Comerciante((Comerciante futuro)) -. pendiente .-> Operar[Registrar operaciones comerciales]
```

Los actores y casos futuros son objetivos de diseño; las líneas punteadas no indican funciones implementadas.

## Modelo entidad-relación

El modelo generado desde SQLAlchemy está en [Modelo de datos](../06_BASE_DATOS/MODELO_DATOS.md); incluye únicamente entidades actualmente definidas. La auditoría heredada y su diagrama se conservan aparte y no describen la nueva API.

## Plan de pruebas y resultados

La estrategia y resultados firmados por ejecución están en [Pruebas](../09_PRUEBAS/PRUEBAS.md). El generador captura Pytest/cobertura, Ruff, mypy y build web con fecha/comando. La integración PostgreSQL requiere una URL a base de prueba aislada. No se afirma ejecución sin esa evidencia.

## Conclusiones provisionales

Se estableció una primera base técnica con autenticación vinculada a membresía, modelos multiempresa y una interfaz web de acceso. Todavía no existe un ERP funcional completo: no se han implementado operaciones comerciales ni gestión de identidades desde UI. La conclusión final del proyecto y métricas de aceptación: **PENDIENTE DE DEFINIR** una vez completadas y evaluadas las iteraciones.

## Recomendaciones

Completar aprovisionamiento y autorización administrativa antes de módulos comerciales; validar cada flujo con PostgreSQL y tests de aislamiento; mantener dinero como Decimal/NUMERIC y registrar movimientos compensatorios; evaluar usabilidad con comercios reales antes de afirmar impacto.
