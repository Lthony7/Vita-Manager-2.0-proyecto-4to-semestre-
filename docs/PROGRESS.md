# Progreso

> **Registro de la fase de auditoría inicial.** Su estado y versiones eran correctos solo al inicio y no representan el avance actual. Consulte el [progreso vigente](development/PROGRESS.md) y el [informe verificable de pruebas](09_PRUEBAS/PRUEBAS.md).

## Fase actual: 0 — preparación y auditoría técnica

**Fecha:** 2026-11-28. **Estado:** documentación base creada; auditoría preliminar iniciada, pendiente de análisis exhaustivo.

### Línea base observada

- Git: rama `main`, commit base `29910ee` (`Initial project upload`), remoto `origin/main`; el árbol estaba limpio al iniciar esta fase.
- Aplicación: Python/Tkinter, entrada `main.py`; pantallas en `Formularios/`; lógica y SQL en `Modulo/`; conexión directa PostgreSQL con `psycopg2` en `Conexion/`.
- Dependencias declaradas: `psycopg2-binary`, Pillow, ReportLab, OpenPyXL y Matplotlib en `requirements.txt`. No se encontraron manifiestos FastAPI, React, Expo, Docker o Alembic durante la inspección inicial.
- Base de datos: scripts SQL manuales, esquema `vita_manager_bd`; tipos monetarios `DECIMAL` presentes en el DDL principal. Hay otros scripts demo/migración que requieren revisión individual.
- Modelos: `Modulo/models.py` define TypedDicts; incluye dinero como `float` y representa la contraseña como `str`.
- Pruebas: no se encontró un directorio/archivo de pruebas en el inventario inicial. No se ejecutaron pruebas en esta fase.

### Riesgos preliminares

1. **Crítico — secreto en código/historial:** `Conexion/conexion_bd.py` contiene una contraseña literal de PostgreSQL. El archivo fue incluido en el commit inicial ya publicado en GitHub. Retirar el literal de la rama actual no elimina copias del historial; rotar/revocar la credencial expuesta y evaluar limpieza coordinada del historial y clones antes de usar el servidor. No reproducir aquí el valor.
2. **Crítico — autenticación heredada:** `Modulo/Login.py`, `Modulo/Usuarios.py` y el esquema SQL consultan/guardan contraseñas directamente, sin hash visible en el código inspeccionado; documentación heredada indica texto plano. Requiere remediación antes de uso real.
3. **Alto — permisos acoplados a escritorio:** controles observados en interfaz/modelos heredados no equivalen a autorización API. Todos los permisos deben verificarse en backend al migrar.
4. **Alto — trazabilidad comercial:** hay operaciones `DELETE` para entidades de negocio en módulos heredados. Revisar qué registros requieren anulación/baja lógica y controles de auditoría.
5. **Medio — pruebas y migraciones:** no se encontró suite de pruebas; scripts SQL manuales no equivalen aún a migraciones Alembic reproducibles.
6. **Medio — secretos/configuración:** la conexión se configura dentro del código y la configuración de escritorio se persiste en `config.json`. Separar preferencias no sensibles de secretos.

### Hecho en esta actualización

- Añadidos `AGENTS.md`, `README.md`, `CHANGELOG.md` y documentos base de arquitectura, requisitos, plan, progreso, datos, API y seguridad.
- No se implementaron módulos comerciales ni se modificaron archivos de la aplicación heredada.

### Pendiente para completar auditoría

- Inventario de módulos, consultas, transacciones, autenticación, autorización, validación, respaldos y borrados.
- Revisar todos los SQL para operaciones destructivas, datos demo y exposición de credenciales.
- Examinar dependencias instaladas/manifiestos, pruebas, configuración de despliegue, Git e historial.
- Definir mitigación del secreto publicado, hashing/migración de contraseñas y política de conservación de documentos.

### Verificación

- Comandos de inspección ejecutados: `git status --short --branch`, `git log -3 --oneline`, lectura de `requirements.txt`, conexión, configuración, modelos y DDL; búsqueda `rg` de secretos, tipos monetarios y operaciones SQL relevantes.
- Pruebas automatizadas: no ejecutadas; la fase fue documental y el inventario inicial no reveló suite de pruebas.
