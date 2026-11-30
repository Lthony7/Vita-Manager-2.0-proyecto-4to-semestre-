# Instrucciones permanentes para TraceFlow (antes Vita Manager 2.0)

## Objetivo y alcance

Construir por fases TraceFlow, un ERP SaaS para comercios de Ecuador. El frontend web es Vue 3 + TypeScript; la API es Python + FastAPI; la persistencia es PostgreSQL mediante SQLAlchemy 2 y Alembic. Flutter es posterior. VITA INTELLIGENCE, modelos predictivos, asistentes e integraciones LLM están fuera de alcance. No desarrollar Android ni módulos comerciales hasta que una fase lo autorice expresamente.

## Reglas obligatorias

- Antes de cada fase, inspeccionar el estado real del repositorio, dependencias y riesgos; proponer un plan breve antes de implementar.
- No borrar ni sobrescribir el proyecto original. Inspeccionar el código real antes de reutilizarlo. Preferir evolución incremental y registrar decisiones.
- No implementar módulos comerciales hasta que el plan de fase los incluya expresamente. No presentar funcionalidades incompletas como terminadas ni dejar botones sin funcionalidad.
- No usar datos simulados en funciones finales. Mantener fixtures/datos de prueba separados de datos reales.
- Nunca almacenar ni publicar secretos o credenciales. Usar configuración externa y ejemplos sin secretos. Si se detectan secretos ya versionados, documentar el riesgo y solicitar rotación; no afirmar que borrarlos del último commit los elimina del historial.
- No guardar contraseñas en texto plano. Usar Argon2 en el backend objetivo.
- Web y Flutter solo acceden a datos a través de la API; nunca conectarse directamente a PostgreSQL. Derivar tenant desde identidad/membresía autenticada, no desde IDs de empresa enviados por el cliente.
- Usar identificadores técnicos en inglés y toda interfaz/documentación de usuario en español.
- Usar `Decimal`/`NUMERIC` para dinero; transacciones y restricciones para ventas, compras, inventario y caja. Evitar duplicados, carreras y borrado físico de documentos comerciales trazables.
- Gestionar errores y validar entradas en los límites del sistema. Usar migraciones versionadas.
- Registrar decisiones de arquitectura, actualizar `docs/development/DEVELOPMENT.md` y `CHANGELOG.md` al cerrar una fase.
- Ejecutar las pruebas disponibles después de cambios de implementación. Informar solo pruebas realmente ejecutadas, resultados y errores pendientes. No introducir pruebas sin necesidad de la fase.
- No realizar operaciones destructivas ni publicar cambios en remoto sin una solicitud expresa.

## Arquitectura objetivo

Monolito modular con routers, schemas, models, repositories, services, permissions y tests. Directorios objetivo: `backend/`, `frontend/`, `database/`, `infrastructure/`, `scripts/` y `docs/`. Seleccionar versiones estables compatibles al iniciar cada fase.

## Proceso de fase

1. Inspeccionar estado, código y dependencias.
2. Identificar riesgos y escribir plan breve.
3. Implementar solo el alcance autorizado.
4. Ejecutar pruebas disponibles y corregir fallos relacionados.
5. Actualizar arquitectura, requisitos, progreso y changelog cuando corresponda.
6. Informar archivos, funcionalidades, comandos, pruebas, pendientes, riesgos y verificación manual.

## Estado inicial

El sistema heredado permanece en la raíz: Python/Tkinter, `psycopg2` y SQL directo. Consultar `docs/development/DEVELOPMENT.md` y `docs/development/PROGRESS.md` antes de iniciar una fase.
