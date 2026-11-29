# Infraestructura

`compose.yaml` levanta solo PostgreSQL para desarrollo local. La API y la web se ejecutan desde sus entornos de desarrollo; así no se añaden servicios de operación que esta fase no necesita. El volumen es persistente: `docker compose down -v` elimina los datos locales y no debe ejecutarse sin intención explícita.

No hay configuración de despliegue público, TLS, proxy, secretos de producción, observabilidad externa ni alta disponibilidad. Diseñarlos en una fase de entrega/despliegue.
