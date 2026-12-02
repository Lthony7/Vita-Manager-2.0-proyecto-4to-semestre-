# Estrategia y resultados de pruebas

Esta sección de resultados se mantiene por el generador. No toma como resultado la existencia de archivos de prueba.

<!-- BEGIN GENERATED CONTENT -->
Estado: **Ejecutado**

Verificaciones ejecutadas por el generador el **2026-12-01T08:40:38-05:00**:

| Verificación | Resultado |
|---|---|
| `backend_pytest_coverage` | Aprobada (código 0) |
| `ruff` | Aprobada (código 0) |
| `ruff_format` | Aprobada (código 0) |
| `mypy` | Aprobada (código 0) |
| `frontend_build` | Aprobada (código 0) |
| `frontend_format` | Aprobada (código 0) |

Resumen de pytest: `129 passed, 8 skipped, 3 warnings in 85.74s (0:01:25)`.

Cobertura de líneas: **89%**.

Pruebas fallidas: ninguna reportada por pytest.
Pruebas omitidas: `SKIPPED [1] tests\test_document_returns.py:195: Requiere PostgreSQL local`; `SKIPPED [1] tests\test_inventory_valuation.py:18: Requiere PostgreSQL local`; `SKIPPED [1] tests\test_platform_access.py:309: Requiere bloqueo transaccional PostgreSQL`; `SKIPPED [1] tests\test_postgres_connection.py:10: Define TEST_DATABASE_URL para probar PostgreSQL real`; `SKIPPED [2] tests\test_stabilization.py:339: Requiere PostgreSQL local de pruebas`; `SKIPPED [1] tests\test_stabilization.py:405: Requiere PostgreSQL local de pruebas`; `SKIPPED [1] tests\test_stabilization.py:452: Requiere PostgreSQL local de pruebas`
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
