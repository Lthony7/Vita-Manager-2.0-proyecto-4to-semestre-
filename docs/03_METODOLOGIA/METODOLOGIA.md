# Metodología de desarrollo

## Enfoque

Se adopta un proceso ágil e incremental inspirado en Scrum, adaptado a un proyecto académico y a una persona o equipo de tamaño por confirmar. Se elige porque permite entregar capacidades pequeñas, revisar evidencia técnica y reorganizar prioridades sin esperar a terminar el ERP completo. No se afirma que hayan ocurrido ceremonias Scrum; sus prácticas se utilizan como marco de planificación.

## Iteraciones previstas

Las iteraciones siguen dependencias funcionales, no fechas predeterminadas:

1. Auditoría, arquitectura y fundamentos técnicos.
2. Autenticación, usuarios, empresas, sucursales, roles y permisos.
3. Clientes, proveedores, productos y categorías.
4. Inventario y kardex.
5. Compras.
6. Ventas, facturas, pagos y caja.
7. Gastos y cuentas por cobrar/pagar.
8. Dashboard, reportes, planes y suscripciones.
9. Integración, hardening, evaluación y entrega académica.

Las fechas, tamaño del equipo, asignaciones y duración real de cada iteración: **PENDIENTE DE DEFINIR**. inteligencia artificial/IA y Flutter quedan fuera de esta etapa.

## Ciclo de trabajo

1. Registrar objetivo, dependencias, riesgos y criterios de aceptación.
2. Diseñar esquema y contrato API antes de reglas comerciales.
3. Implementar modelo/migración, servicio/reglas, endpoint y permisos.
4. Integrar UI con validaciones, carga y errores reales.
5. Ejecutar pruebas disponibles, corregir defectos críticos y registrar resultados.
6. Actualizar manuales, estado, changelog y evidencias.

## Seguimiento y cambios

El trabajo se registra en Git, tareas/Issues del repositorio si se utilizan y el progreso documental. Los cambios de alcance deben actualizar requisitos/plan y dejar el motivo en el registro de iteración. No se inventan reuniones, responsables, fechas ni decisiones históricas.

## Criterios de aceptación

- El requisito está vinculado con código y una prueba reproducible.
- El tenant y permisos se validan en backend.
- Se cubren caminos válido, inválido y límites relevantes.
- Persistencia/migración funciona con el motor objetivo o se declara la limitación.
- La interfaz no presenta operaciones ficticias ni botones inactivos.
- Se actualiza la documentación generada y manual.

## Definition of Done

La funcionalidad está revisada, migración versionada, validaciones y autorización implementadas, pruebas relacionadas aprobadas, build y análisis estático ejecutados, mensajes de interfaz claros, documentación actualizada y limitaciones conocidas registradas. Si alguna condición falla, se informa como parcial y no terminada.

## Plantilla de avance por iteración

```markdown
### Iteración N — título
- Período real: PENDIENTE DE DEFINIR
- Objetivo:
- Requisitos incluidos:
- Dependencias/riesgos:
- Actividades completadas (evidencia):
- Pruebas y comandos/resultados:
- Decisiones y cambios de alcance:
- Entregables:
- Pendiente/bloqueado:
- Criterios DoD satisfechos:
```
