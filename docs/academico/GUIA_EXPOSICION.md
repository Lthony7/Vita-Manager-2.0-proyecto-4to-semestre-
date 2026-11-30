# Guía para presentar TraceFlow (antes VITA MANAGER 2.0) a tutores

## Orden sugerido de exposición

1. **Contexto:** mostrar el repositorio heredado y explicar que la auditoría fue estática; el sistema Tkinter original se conserva.
2. **Problema técnico:** explicar el acoplamiento escritorio/SQL y la necesidad de separar UI, reglas y datos con aislamiento por comercio.
3. **Objetivo y alcance:** presentar la plataforma web planificada y aclarar que Android e IA están fuera del alcance.
4. **Arquitectura:** mostrar Vue → REST FastAPI → SQLAlchemy → PostgreSQL, migraciones Alembic y control tenant.
5. **Demo verificable:** abrir el formulario de login, explicar la selección de membresía y el contexto leído por `/auth/me`. No usar una cuenta inventada; para demo hace falta identidad configurada fuera de la app.
6. **Datos y seguridad:** mostrar tablas de identidad y claves compuestas; indicar controles existentes y limitaciones de sesión.
7. **Calidad:** ejecutar `python scripts/generate_docs.py --run-checks`, enseñar fecha, comandos, aprobadas/fallidas/omitidas y cobertura.
8. **Plan:** presentar iteraciones y separar módulos existentes, parciales y pendientes.
9. **Cierre:** explicar próximos pasos, riesgos y qué evidencia falta.

## Preguntas previsibles

- ¿Cómo evita un usuario seleccionar la empresa de otro? El servidor vincula usuario y membresía del JWT, reconsulta estado y obtiene de allí el tenant; el ID enviado por cliente no autoriza.
- ¿Ya es un ERP completo? No. Existe identidad base y shell web; módulos comerciales y administración de usuarios/empresas siguen pendientes.
- ¿Se comprobó PostgreSQL real? No en la verificación disponible. Hay prueba SQLite y generación SQL offline de migración; el despliegue a PostgreSQL real requiere ejecutarse con una instancia preparada.
- ¿Qué significa la cobertura? Es la medida de líneas/ramas visitadas por la suite ejecutada, no demuestra ausencia de defectos ni reemplaza aceptación funcional.
- ¿Qué hizo el equipo según Scrum? Solo presentar actividades que estén registradas en Git/progreso. Reuniones y calendario histórico: **PENDIENTE DE DEFINIR**.

## Checklist previo

- Reemplazar marcadores institucionales **PENDIENTE DE DEFINIR** con información autorizada.
- Ejecutar generación documental en el mismo commit que se presentará.
- Comprobar que README, código, informes y captura de demo corresponden al mismo estado.
- Usar datos de prueba aislados y no mostrar secretos ni credenciales heredadas.
- No declarar funciones futuras como terminadas ni usar capturas ficticias.
