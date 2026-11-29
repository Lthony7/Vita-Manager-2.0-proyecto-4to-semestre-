# Diagramas Mermaid - VITA MANAGER

Estos archivos contienen diagramas en sintaxis **Mermaid** que puedes visualizar en:

- **GitHub / GitLab:** al abrir un `.mmd` o `.md` que los incluya, muchos repos los renderizan.
- **Editor:** VS Code con la extensión "Mermaid" o "Markdown Preview Mermaid Support".
- **Web:** [mermaid.live](https://mermaid.live): pega el contenido del archivo y verás el diagrama.

## Archivos

| Archivo | Descripción |
|---------|-------------|
| `diagrama_clases.mmd` | Diagrama de clases: ConexionDB, módulos (Login, Usuarios, Clientes, etc.), vistas (FormLoginDesigner, MainMenu, *View) y relaciones. |
| `diagrama_casos_uso.mmd` | Casos de uso y actores (Administrador, Vendedor, Bodega). Representado como flowchart con límite del sistema. |
| `diagrama_er_bd.mmd` | Modelo Entidad-Relación de la base de datos PostgreSQL: usuarios, clientes, productos, facturas, ventas y sus relaciones. |

## Cómo ver un diagrama en mermaid.live

1. Abre [https://mermaid.live](https://mermaid.live).
2. Copia todo el contenido del archivo `.mmd` (desde la primera línea hasta la última).
3. Pégalo en el panel izquierdo.
4. El diagrama se actualizará a la derecha; puedes exportar como PNG o SVG.
