# API REST

## Estado

No se encontró backend FastAPI ni contrato API en la inspección inicial. Este documento registra los límites objetivo; no describe endpoints implementados.

## Diseño objetivo

- FastAPI como única interfaz de clientes web y móvil hacia PostgreSQL.
- Validación de entrada/salida con Pydantic y contratos versionados.
- Separar routers, schemas, services, repositories, models y permissions.
- Autenticación JWT; autorización por permiso en backend para cada operación protegida.
- Errores con formato coherente, códigos HTTP adecuados, paginación y filtros definidos por recurso.
- Operaciones comerciales transaccionales, con control de concurrencia e idempotencia donde corresponda.
- Documentación OpenAPI y pruebas automatizadas de contratos y permisos.

## Pendiente de decisión

Prefijo/versionado, ciclo de vida de tokens, política CORS, límites de tasa, formato de errores, paginación, idempotency keys, política de auditoría y estrategia de compatibilidad. Resolver antes de implementar endpoints comerciales.
