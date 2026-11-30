# Presentación del proyecto

## Identificación

**Nombre:** TraceFlow (antes VITA MANAGER 2.0)
**Tipo:** sistema web de gestión comercial multiempresa para tiendas y comercios pequeños y medianos.  
**Institución, carrera, asignatura, tutor, autores y período:** **PENDIENTE DE DEFINIR**.

## Contexto y problema

El proyecto se plantea para apoyar operaciones comerciales que suelen requerir control coherente de clientes, catálogo, existencias, compras, ventas, caja, pagos y reportes. El repositorio de partida contiene una aplicación de escritorio en Python/Tkinter y PostgreSQL; la auditoría estática detectó acoplamiento entre interfaz, SQL y lógica, y ausencia de aislamiento multiempresa en la aplicación heredada. No se cuenta con un estudio de campo, muestra de comercios ni mediciones de impacto: **PENDIENTE DE DEFINIR**.

## Propuesta

Evolucionar el proyecto hacia una plataforma web con Vue 3 y TypeScript, API Python/FastAPI y PostgreSQL. La API aplica reglas y permisos; el contexto de empresa se deriva de una membresía autenticada. El diseño prevé separar los datos por empresa y sucursal y construir funciones por entregas incrementales verificables.

## Objetivo general

Diseñar y desarrollar progresivamente una plataforma web de gestión comercial multiempresa que centralice operaciones de pequeños y medianos comercios con control de acceso y persistencia transaccional.

## Objetivos específicos

1. Auditar el sistema de escritorio y documentar los riesgos de su evolución.
2. Establecer una arquitectura modular web con API y persistencia PostgreSQL versionada.
3. Implementar identidad, contexto multiempresa y autorización del lado servidor.
4. Desarrollar los módulos comerciales definidos en requisitos, validándolos con pruebas automatizadas.
5. Mantener evidencia reproducible, documentación técnica y guías de operación.

Los objetivos describen el propósito del proyecto; no significan que todos los módulos estén implementados.
