# Infraestructura

`compose.yaml` levanta solo PostgreSQL para desarrollo local. La API y la web se ejecutan desde sus entornos de desarrollo; así no se añaden servicios de operación que esta fase no necesita. El volumen es persistente: `docker compose down -v` elimina los datos locales y no debe ejecutarse sin intención explícita.

No hay configuración de despliegue público, TLS, proxy, secretos de producción, observabilidad externa ni alta disponibilidad. Diseñarlos en una fase de entrega/despliegue.


## Pruebas de estabilización

`compose.test.yaml` usa PostgreSQL 17 efímero y puerto 55440 limitado a loopback, separado del volumen de desarrollo. La credencial incluida es pública de pruebas. No contiene datos reales. En esta fase solo se validó su YAML: Docker no está instalado; las pruebas SQL reales se ejecutan con PostgreSQL 18 temporal local. El volumen de desarrollo mantiene su nombre para no perder acceso a datos existentes.
