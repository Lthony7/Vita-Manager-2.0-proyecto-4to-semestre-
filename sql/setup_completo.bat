@echo off
cd /d "%~dp0"
REM ============================================================
REM VITA MANAGER - Configuracion completa de base de datos
REM Requiere: PostgreSQL instalado y psql en el PATH
REM Ajuste PGPASSWORD si su contrasena es diferente
REM ============================================================

set PGPASSWORD=Antho2018
set PGHOST=localhost
set PGUSER=postgres
set PGPORT=5432

echo Creando base de datos vita_manager...
psql -U %PGUSER% -h %PGHOST% -p %PGPORT% -d postgres -c "CREATE DATABASE vita_manager;" 2>nul
if errorlevel 1 (
    echo La base de datos puede ya existir. Continuando...
) else (
    echo Base de datos creada.
)

echo.
echo Creando esquema y tablas...
psql -U %PGUSER% -h %PGHOST% -p %PGPORT% -d vita_manager -f "01_crear_tablas.sql"
if errorlevel 1 (
    echo Error al ejecutar 01_crear_tablas.sql
    pause
    exit /b 1
)

echo.
echo Ejecutando migraciones...
for %%f in (migracion_facturas.sql migracion_venta_id_factura.sql migracion_clientes_telefono_direccion.sql migracion_comprobantes_anulada.sql migracion_vendedor_facturas.sql migracion_eventos.sql migracion_abonos.sql 07_caja.sql) do (
    if exist %%f (
        echo - %%f
        psql -U %PGUSER% -h %PGHOST% -p %PGPORT% -d vita_manager -f %%f 2>nul
    )
)

echo.
echo Insertando usuarios del sistema...
psql -U %PGUSER% -h %PGHOST% -p %PGPORT% -d vita_manager -f "05_usuarios_sistema.sql"
if errorlevel 1 (
    echo Error al insertar usuarios.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo Configuracion completada.
echo Usuarios para iniciar sesion:
echo   Administrador 1: Admin / 12345
echo   Administrador 2: Admin2 / 123456
echo   Vendedor 1: ana.martinez / vend2024
echo   Vendedor 2: pedro.gomez / ventas01
echo   Bodeguero: roberto.vega / bodega24
echo ============================================================
pause
