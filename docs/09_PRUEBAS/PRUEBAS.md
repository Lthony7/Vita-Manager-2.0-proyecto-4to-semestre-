# Estrategia y resultados de pruebas

Esta sección de resultados se mantiene por el generador. No toma como resultado la existencia de archivos de prueba.

<!-- BEGIN GENERATED CONTENT -->
Estado: **Ejecutado**

Verificaciones ejecutadas por el generador el **2026-11-30T22:10:20-05:00**:

| Verificación | Resultado |
|---|---|
| `backend_pytest_coverage` | Aprobada (código 0) |
| `ruff` | Aprobada (código 0) |
| `ruff_format` | Aprobada (código 0) |
| `mypy` | Aprobada (código 0) |
| `frontend_build` | Aprobada (código 0) |
| `frontend_format` | Aprobada (código 0) |

Resumen de pytest: `126 passed, 3 warnings in 219.59s (0:03:39)`.

Cobertura de líneas: **88%**.

Pruebas fallidas: ninguna reportada por pytest.
Pruebas omitidas: ninguna reportada por pytest.
Advertencias relevantes: `.\backend\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.`; `C:\Python314\Lib\contextlib.py:148: SAWarning: Skipped unsupported reflection of expression-based index uq_products_company_sku_normalized`; `C:\Python314\Lib\contextlib.py:148: SAWarning: Skipped unsupported reflection of expression-based index uq_categories_company_name_normalized`
Comprobaciones fallidas: ninguna.
Comprobaciones no disponibles: ninguna.

La salida completa, warnings y errores queda registrada en `docs/_generated/verification.json`.

El contenido automatizado diferencia comprobaciones realmente ejecutadas del estado pendiente; no se infieren resultados desde archivos de prueba.
<!-- END GENERATED CONTENT -->

## Alcance de la suite actual

La suite Pytest del backend cubre salud, OpenAPI, hash/token, errores de acceso, selección de membresía, contexto tenant, permiso y restricciones cross-tenant con SQLite. La prueba PostgreSQL es de integración y solo corre si está definido `TEST_DATABASE_URL` para una base aislada.

## Repetición manual

```powershell
cd backend
pytest -q --cov=app --cov-report=term-missing
ruff check .
ruff format --check .
mypy app
cd ..\frontend
npm run build
npm run format:check
```

La salida íntegra que captura el generador se guarda en `docs/_generated/verification.json`; revisar ese archivo para errores, advertencias y cobertura exacta.

En CI, `.github/workflows/quality-docs.yml` instala las dependencias declaradas, ejecuta el generador con `--run-checks` y valida los bloques generados con `--check`. La integración PostgreSQL se mantiene omitida sin una base de prueba configurada.
