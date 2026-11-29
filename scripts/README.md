# Scripts

## Generación de documentación

Desde la raíz del repositorio:

```powershell
python scripts/generate_docs.py
python scripts/generate_docs.py --run-checks
python scripts/generate_docs.py --check
```

El generador lee manifiestos y lockfiles web/Python, rutas FastAPI, modelos SQLAlchemy, árbol del checkout y changelog. Con `--run-checks` ejecuta Pytest con cobertura, Ruff, mypy, build y formato web; registra salida, códigos de terminación y fecha en `docs/_generated/verification.json`. Si una herramienta o dependencia no está instalada, se marca como no disponible/fallida; no se inventan resultados.

Los documentos objetivo separan secciones manuales y autogeneradas con marcadores HTML. Los documentos sin esos marcadores se conservan. Después de cambios relevantes de dependencias, rutas, modelos o suites, ejecutar el generador y revisar el diff documental antes del commit.

`--check` verifica bloques generados sin escribirlos y normaliza solo la fecha de generación. El workflow de GitHub Actions invoca `--run-checks` y luego `--check` en pushes y pull requests; una diferencia de contenido generado hace fallar la comprobación.

Esta carpeta no incluye scripts de seed; no se crean usuarios, empresas ni permisos ficticios. Los scripts SQL de la raíz `sql/` pertenecen al sistema heredado y no deben ejecutarse contra el nuevo esquema.
