# Resumen ejecutivo

TraceFlow (antes VITA MANAGER 2.0) es la evolución web multiempresa de un sistema de escritorio de gestión comercial. La propuesta técnica reemplaza una interfaz Tkinter con acceso directo a PostgreSQL por un frontend Vue 3/TypeScript y una API FastAPI conectada a PostgreSQL. El backend mantiene las reglas y deriva la empresa activa de la membresía autenticada.

La revisión del repositorio dio lugar a una auditoría del legado y a una nueva estructura técnica. La primera entrega funcional incluye hash/verificación Argon2id, autenticación JWT, selección de membresía, lectura del contexto tenant y formulario web de acceso. Los modelos iniciales cubren identidad, empresas, sucursales, roles y permisos.

El estado actual es inicial: no están disponibles operaciones comerciales, administración web de empresas/usuarios/roles ni un despliegue productivo. Los resultados de pruebas, cobertura y build se actualizan con comandos reproducibles y se enlazan desde el expediente. La evidencia de PostgreSQL real y validación con usuarios todavía debe obtenerse.

Institución, autores, tutor, calendario, población/usuarios participantes y resultados de evaluación de impacto: **PENDIENTE DE DEFINIR**.
