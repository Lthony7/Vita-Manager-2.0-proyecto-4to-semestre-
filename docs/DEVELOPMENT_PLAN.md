# Plan de desarrollo

> **Plan inicial sustituido.** El orden funcional actual está en [Evolución](12_EVOLUCION/MEJORAS_FUTURAS.md) y el estado en [progreso](development/PROGRESS.md). Se conserva esta propuesta como antecedente.

El trabajo se ejecutará incrementalmente. Cada fase inicia con inspección del estado real, dependencias y riesgos, seguido de un plan breve; cierra con pruebas disponibles, documentación, pendientes y verificación manual.

## Fases propuestas

0. **Preparación y auditoría técnica** (actual): preservar legado; registrar instrucciones; inventariar arquitectura, dependencias, esquema, pruebas, seguridad, datos y despliegue. Entregar hallazgos priorizados y opciones de mitigación.
1. **Decisiones y diseño**: resolver modelo multiempresa, convivencia/migración de datos, límites de módulos, contrato API, despliegue y versiones compatibles.
2. **Base de plataforma**: establecer estructura backend/web/mobile/infraestructura, configuración segura, CI y migraciones iniciales; conservar intacto el legado.
3. **Identidad y acceso**: empresas, usuarios, roles, permisos, autenticación y auditoría base.
4. **Maestros y ubicaciones**: sucursales/bodegas, clientes, proveedores, productos y categorías.
5. **Inventario y compras**: Kardex, compras, concurrencia y trazabilidad.
6. **Ventas y caja**: POS, facturación interna, abonos, cuentas por cobrar, arqueos, devoluciones y gastos.
7. **Consultas y operación**: dashboard, reportes, notificaciones, respaldos/restauración y módulos aprobados restantes.
8. **Endurecimiento y entrega**: pruebas integrales, seguridad, rendimiento, despliegue, manuales y plan de migración.

Las fases 1–8 son propuestas, no autorización automática para cambios de gran alcance. No se implementan módulos comerciales en la fase 0. Reordenar o dividir fases según hallazgos.

## Criterio de salida de fase 0

Inventario verificable, riesgos priorizados con evidencia/ruta, lista de pruebas ejecutables o brechas, decisiones que requieren al usuario y plan de remediación antes de exponer datos reales.
