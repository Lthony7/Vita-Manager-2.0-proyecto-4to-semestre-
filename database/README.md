# Base de datos nueva

Este directorio contiene documentación y diagramas del modelo base SaaS. Las migraciones ejecutables están en `backend/app/db/migrations/` para que esquema y modelos SQLAlchemy evolucionen juntos.

La primera revisión crea identidad/tenancy (empresas, sucursales, usuarios, membresías, roles, permisos y tablas de asignación). No crea entidades comerciales. El esquema de escritorio en `sql/` es legado separado; no se importa ni modifica automáticamente.

Los datos opcionales de ejemplo para la aplicación web están en [demo/README.md](demo/README.md). Se cargan solo mediante una acción explícita y permanecen separados del esquema heredado y de las migraciones.
