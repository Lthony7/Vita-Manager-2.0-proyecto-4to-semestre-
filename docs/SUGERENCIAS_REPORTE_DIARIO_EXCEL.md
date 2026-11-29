# Sugerencias: Implementar Reporte Diario (Excel) en Vita Manager

## Análisis del Excel `reportes Proyecto_vita_manager.xlsx`

El archivo contiene una hoja **"Jere"** con ~2840 filas y 32 columnas. La estructura se repite por **bloques diarios** (~11 filas por día):

| Fila | Contenido | Equivalente en Vita Manager |
|------|-----------|-----------------------------|
| 1 | Fecha, monto inicial, monto cierre | **Caja** (fecha, caja_inicial, caja_final) |
| 2-3 | Precios / cantidades | Productos o ventas |
| 4 | Categorías (lit, med, cuart, qp, qg, h, pv, sem, chg, chp, crema, avl, UHT...) | **Productos** por marca/categoría |
| 5 | venta, monto, ret ant | **Facturas** (ventas del día) |
| 6 | cobros, monto, salida | **Abonos** (cobros a facturas) |
| 7 | fios, monto, retorno | **Facturas pendientes** / fiados |
| 8 | combust | **Movimiento Caja** (egreso tipo Combustible) |
| 9 | desc, faltante | Descuentos / ajustes |
| 10 | otros | Otros egresos |
| 11 | clientes, fios, cobros | Resumen por cliente |
| 12+ | Detalle por cliente (ej: ramirez 44,65) | **Abonos por cliente** |

---

## Plan de Implementación Sugerido

### Fase 1: Reporte Diario de Caja (prioridad alta)

**Objetivo:** Generar un reporte diario que reemplace el Excel manual, usando datos de Vita Manager.

**Archivos a crear/modificar:**
- `Modulo/Reportes.py` → método `reporte_diario_caja(fecha)`
- `Formularios/formulario_reportes.py` → botón "📋 Reporte Diario"
- `Util/Exportaciones.py` → función `exportar_reporte_diario_excel(datos, ruta)`

**Datos a incluir (desde BD):**
- **Caja:** monto_inicial, total_ingresos, total_egresos, caja_final
- **Facturas del día:** total ventas, cantidad
- **Abonos del día:** total cobros
- **Movimientos de caja:** desglose por concepto (ingresos/egresos)
- **Facturas pendientes:** saldo total fiado

**Salida:** Excel con formato similar al original (fecha, resumen caja, ventas, cobros, egresos, detalle).

---

### Fase 2: Reporte por Cliente (cobros / fiados)

**Objetivo:** Mostrar cobros y saldos por cliente, como la fila "ramirez 44,65".

**Datos:**
- Clientes con facturas pendientes
- Abonos del día por cliente
- Saldo pendiente por cliente

**Implementación:**
- Método `Reportes.reporte_cobros_por_cliente(fecha)`
- Sección en el reporte diario o reporte independiente

---

### Fase 3: Reporte por Producto / Categoría

**Objetivo:** Desglose de ventas por producto o categoría (lit, med, cuart, etc.).

**Consideración:** El Excel usa categorías fijas (lit, med, cuart...). En Vita Manager los productos tienen `marca`. Opciones:
- **A)** Crear campo `categoria` en `producto` y mapear (lit, med, cuart, etc.)
- **B)** Usar `marca` como categoría y agrupar ventas por marca
- **C)** Mantener solo "Top Productos" actual y añadir filtro por rango de fechas

---

### Fase 4: Plantilla Excel con formato idéntico

**Objetivo:** Generar un Excel que replique el layout exacto del archivo original.

**Implementación:**
- Función `exportar_reporte_diario_formato_legacy(fecha, ruta)` en `Util/Exportaciones.py`
- Usar `openpyxl` para escribir en celdas específicas (A1, B1, etc.) según el diseño del Excel
- Permitir elegir fecha y exportar

---

## Resumen de Archivos a Crear/Modificar

| Archivo | Cambio |
|---------|--------|
| `Modulo/Reportes.py` | + `reporte_diario_caja(fecha)` |
| | + `reporte_cobros_por_cliente(fecha)` |
| `Formularios/formulario_reportes.py` | + Botón "Reporte Diario" |
| | + Botón "Cobros por Cliente" |
| `Util/Exportaciones.py` | + `exportar_reporte_diario_excel(datos, ruta)` |
| | + `exportar_reporte_diario_formato_legacy(...)` (opcional) |
| `sql/` | Migración para `producto.categoria` (solo si Fase 3-A) |

---

## Orden Recomendado

1. **Fase 1** – Reporte Diario de Caja (máximo valor, datos ya existen)
2. **Fase 2** – Cobros por cliente (complementa caja)
3. **Fase 4** – Plantilla Excel formato legacy (si se necesita compatibilidad con el Excel actual)
4. **Fase 3** – Categorías de producto (si el negocio lo requiere)

---

## Ejemplo de Estructura de Datos para Reporte Diario

```python
{
    "fecha": "2026-02-13",
    "caja": {
        "monto_inicial": 100.00,
        "total_ingresos": 250.00,
        "total_egresos": 45.00,
        "saldo_final": 305.00
    },
    "ventas": {"total": 227.65, "cantidad_facturas": 5},
    "cobros": {"total": 40.00, "cantidad_abonos": 2},
    "egresos_detalle": [{"concepto": "Transporte", "monto": 20.00}, ...],
    "clientes_cobros": [{"cliente": "Ramirez", "cobrado": 44.65, "pendiente": 0}, ...]
}
```
