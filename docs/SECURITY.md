# Seguridad

## Riesgos detectados en la inspección inicial

1. `Conexion/conexion_bd.py` incluye una contraseña de PostgreSQL dentro del código. El archivo se publicó en el commit inicial del repositorio remoto. Tratar el secreto como comprometido: quien administre la base debe rotarlo/revocarlo y revisar accesos. Eliminarlo de un commit nuevo no limpia el historial Git; cualquier reescritura de historial requiere coordinación con colaboradores y clones.
2. La autenticación heredada en `Modulo/Login.py` compara la contraseña suministrada con el valor guardado; `Modulo/Usuarios.py` inserta y actualiza directamente ese valor. El esquema `sql/01_crear_tablas.sql` declara `password VARCHAR(100)`. No se observó hashing en esas rutas. No usar cuentas heredadas en producción hasta migrar a Argon2 con flujo seguro de cambio/reset.
3. Formularios y lógica de escritorio no son una frontera de autorización suficiente para la API futura. Validar roles/permisos en backend.
4. Revisar exportaciones, respaldos y documentos, registros de errores, SQL demo y acceso a datos personales antes de procesar información real.

## Controles obligatorios del destino

- Secretos solo en almacenes/configuración segura fuera de Git; validar variables requeridas al iniciar; no registrar valores secretos.
- Hash Argon2, JWT con expiración y validación de emisor/audiencia/algoritmo; nunca almacenar tokens de forma insegura.
- Autorización backend por recurso/acción, separación por empresa/sucursal y mínimo privilegio en PostgreSQL.
- TLS en tránsito; validación de entrada; consultas parametrizadas; límites de tasa y protección contra abuso donde aplique.
- Auditoría de acciones sensibles sin guardar contraseñas, tokens ni datos innecesarios.
- Restauraciones, exportaciones y cargas de archivos con controles de acceso y registro.
- Revisión de dependencias, configuración de despliegue, cabeceras web y política de respaldo/retención.

## Estado de remediación

Los hallazgos son preliminares y aún no remediados por esta fase documental. Antes de manejar datos reales: rotar secreto expuesto, eliminarlo del código activo, definir gestión segura de secretos y resolver contraseñas heredadas. La limpieza de historial debe tratarse aparte y coordinadamente; no se ha reescrito el historial.
