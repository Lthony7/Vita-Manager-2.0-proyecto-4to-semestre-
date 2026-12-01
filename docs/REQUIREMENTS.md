# Requisitos

> **Propuesta histórica.** La sección tecnológica refleja una versión previa (React Native/Expo) y no es el alcance vigente. Consulte [requisitos actuales](02_REQUISITOS/REQUISITOS.md), que distinguen planificado de implementado.

## Propósito

Transformar TraceFlow, originalmente de escritorio, en un ERP comercial seguro y multiplataforma para pymes retail de Ecuador.

## Requisitos de producto

El producto objetivo debe ofrecer aplicaciones web y Android conectadas a una API REST central y PostgreSQL. Módulos previstos: autenticación; usuarios/roles/permisos; empresas; sucursales/bodegas; clientes; proveedores; productos/categorías; inventario/Kardex; compras; ventas/POS; facturación interna; caja/arqueos; abonos/cuentas por cobrar; cuentas por pagar; gastos; finanzas; devoluciones; dashboard; reportes; códigos de barras/QR; notificaciones; recursos humanos; auditoría; configuración; respaldos/restauración.

La lista es alcance previsto, no funcionalidad implementada. Priorización y criterios de aceptación se establecerán por fase.

## Stack objetivo

- Backend: Python, FastAPI, SQLAlchemy 2, Alembic, Pydantic.
- Datos: PostgreSQL.
- Web: React, TypeScript, Vite, Tailwind CSS, shadcn/ui, TanStack Query; Zustand cuando sea necesario; Recharts para gráficos.
- Android: React Native y Expo.
- Seguridad: JWT y Argon2.
- Documentos: ReportLab y OpenPyXL.
- Calidad: Pytest, Playwright y pruebas móviles.
- Infraestructura: Docker y Docker Compose.

Las versiones deben seleccionarse como estables y compatibles antes de la implementación.

## Requisitos no funcionales y reglas

- Seguridad: no secretos en código; permisos backend; clientes sin acceso directo a la base de datos.
- Integridad: `Decimal`/`NUMERIC`, transacciones, controles de concurrencia e idempotencia en operaciones críticas.
- Trazabilidad: migraciones versionadas y conservación lógica de documentos comerciales.
- Mantenibilidad: monolito modular, validación de entradas, manejo consistente de errores y decisiones documentadas.
- Localización: experiencia y documentación de usuario en español; identificadores técnicos en inglés.
- Pruebas: ejecutar las disponibles tras cada implementación y reportar resultados comprobables.
- Datos de prueba separados de datos reales; inteligencia artificial e integraciones de IA fuera de alcance.

## Estado de requisitos

Este archivo registra requisitos de destino, no certifica conformidad del sistema actual. La trazabilidad requisito/criterio/prueba se completará en las fases de análisis e implementación.
