# Arquitectura

> **Documento histórico de auditoría inicial.** Su diagnóstico describe el checkout anterior a la nueva plataforma y la propuesta React/Expo quedó reemplazada. Para arquitectura vigente consulte [docs/04_ARQUITECTURA/ARQUITECTURA.md](04_ARQUITECTURA/ARQUITECTURA.md) y [docs/architecture/ARCHITECTURE.md](architecture/ARCHITECTURE.md).

## Sistema existente observado

La aplicación actual es una aplicación de escritorio Python/Tkinter iniciada desde `main.py`. Las pantallas se encuentran en `Formularios/`, la lógica de dominio/acceso a datos está mezclada en `Modulo/`, `Conexion/conexion_bd.py` abre conexiones directas con `psycopg2`, y `sql/` contiene creación de esquema, datos demo y scripts de migración manuales. `Modulo/models.py` contiene TypedDicts de documentación, no modelos ORM. No hay evidencia de una API, frontend web, cliente móvil ni Alembic en el estado inspeccionado.

## Arquitectura objetivo

Monolito modular con API REST central FastAPI y PostgreSQL. Los clientes web y móvil consumen exclusivamente la API.

```text
web (React/TypeScript) ─┐
                        ├─ HTTPS / REST ─ backend (FastAPI)
mobile (React Native) ──┘                    │
                                  routers → schemas → services
                                             ↓       ↓
                                      permissions  repositories
                                                     ↓
                                     SQLAlchemy 2 / Alembic
                                                     ↓
                                                PostgreSQL
```

Separar `backend/`, `web/`, `mobile/`, `infrastructure/`, `scripts/` y `docs/`. Las versiones y límites concretos se decidirán y registrarán antes de la fase de scaffolding.

## Decisiones y restricciones

- Mantener el legado mientras se migra incrementalmente; no sobrescribirlo.
- Autenticación JWT y contraseñas Argon2 en backend; autorización comprobada en cada endpoint protegido.
- Datos monetarios con `Decimal`/`NUMERIC`; operaciones comerciales transaccionales e idempotentes donde aplique.
- Alembic como mecanismo versionado de evolución del esquema.
- No incluir integración de IA en el alcance actual.

## Decisiones pendientes

- Estrategia de convivencia/migración de datos del esquema heredado.
- Multiempresa, aislamiento de tenant y modelo de sucursales/bodegas.
- Contratos API, versionado, observabilidad, almacenamiento de documentos y despliegue.
- Versiones exactas de runtime y dependencias, a fijar por fase con compatibilidad verificada.

No inferir decisiones pendientes como si ya estuvieran aprobadas.
