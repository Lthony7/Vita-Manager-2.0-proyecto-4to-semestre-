# Sugerencias de mejora: Facturas, Devoluciones, Reembolsos y Cambios

Este documento recoge las sugerencias para extender el módulo de facturación de VITA MANAGER: visualización de facturas, modificaciones, verificación de productos y flujo de devoluciones/reembolsos/cambios.

---

## 1. Visualización de facturas (implementado)

- **Menú:** Opción "Facturas" debajo de "Ventas" en el menú lateral.
- **Listado:** Tabla con facturas (código, cliente, fecha, total, estado).
- **Detalle:** Al hacer doble clic o "Ver detalle" se abre una ventana con:
  - Datos de la factura (código, cliente, fecha, total, estado, método de pago).
  - Líneas del pedido (producto, cantidad, total).
  - Botón "Marcar como pagada" si la factura está en estado `pendiente_pago`.

---

## 2. Modificación de facturas

**Sugerencias:**

- **Antes de cobro:** Permitir editar líneas (cantidad, quitar producto) o anular la factura si aún está en `pendiente_pago`.
- **Después de cobro:** No modificar la factura original; registrar ajustes mediante notas de crédito o devoluciones (ver más abajo).
- **Observaciones:** Usar el campo `observaciones` de la tabla `facturas` para anotar correcciones o aclaraciones sin cambiar totales.

**Implementación posible:**

- En el detalle de factura, si `estado == 'pendiente_pago'`, mostrar botón "Anular factura" que ponga la factura en estado `anulada` y devuelva el stock de las ventas asociadas.
- Añadir en `facturas` un estado `anulada` y en la migración SQL: `ALTER TABLE facturas ADD CONSTRAINT ... CHECK (estado IN ('pendiente_pago', 'pagado', 'anulada'))` (o ampliar según necesidad).

---

## 3. Verificación de productos (post-factura)

**Objetivo:** Tras emitir la factura, poder comprobar que los productos entregados coinciden y detectar daños o caducidad.

**Sugerencias:**

- **Listado por factura:** Ya existe en el detalle de factura (líneas del pedido). Añadir si hace falta: lote, fecha de caducidad (si se guarda en productos).
- **Productos con fecha de caducidad:** Si en la tabla `productos` se añade `fecha_caducidad` (o en una tabla de lotes), en el detalle de la factura mostrar advertencia cuando un producto esté próximo a caducar o caducado.
- **Checklist de verificación:** Opción en el detalle de factura: "Verificación de entrega" con casillas por línea (recibido OK / dañado / caducado) y campo de notas.

---

## 4. Devoluciones

**Flujo sugerido:**

1. Desde **Facturas** → detalle de una factura → botón "Registrar devolución".
2. Seleccionar líneas y cantidades a devolver (por producto dañado o con fecha de caducidad).
3. Al confirmar:
   - Crear registro de **devolución** (nueva tabla `devoluciones`: id, factura_id, fecha, usuario_id, estado, observaciones).
   - Crear **líneas de devolución** (tabla `devolucion_lineas`: id, devolucion_id, venta_id, producto_id, cantidad, motivo: 'danado' | 'caducidad' | 'otro').
   - Devolver stock a `productos` (aumentar `stock` por cada línea).
   - Opcional: marcar la venta original o factura como "parcialmente devuelta" si se quiere trazabilidad.

**Esquema SQL sugerido:**

```sql
CREATE TABLE devoluciones (
    id SERIAL PRIMARY KEY,
    factura_id INTEGER NOT NULL REFERENCES facturas(id),
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    usuario_id INTEGER REFERENCES usuarios(id),
    estado VARCHAR(20) DEFAULT 'completada',
    observaciones TEXT
);

CREATE TABLE devolucion_lineas (
    id SERIAL PRIMARY KEY,
    devolucion_id INTEGER NOT NULL REFERENCES devoluciones(id),
    venta_id INTEGER NOT NULL REFERENCES ventas(id),
    producto_id INTEGER NOT NULL REFERENCES productos(id),
    cantidad INTEGER NOT NULL,
    motivo VARCHAR(30)  -- 'danado', 'caducidad', 'otro'
);
```

---

## 5. Reembolso

**Sugerencias:**

- **Reembolso total:** Si se devuelve toda la factura, ofrecer "Registrar reembolso" que:
  - Cree la devolución (y líneas) como arriba.
  - Registre el reembolso en una tabla `reembolsos` (id, factura_id, devolucion_id, monto, metodo, fecha) para control de caja.
- **Reembolso parcial:** Por cada devolución parcial, calcular el monto a reembolsar (suma de totales de líneas devueltas) y registrarlo en `reembolsos` vinculado a la devolución.
- **Métodos:** Efectivo, transferencia, nota de crédito para compra futura. Guardar en `reembolsos.metodo`.

---

## 6. Cambio de producto

**Sugerencias:**

- **Mismo producto (cambio por unidad dañada):** Tratarlo como devolución de 1 unidad + nueva venta de 1 unidad del mismo producto (o flujo simplificado "cambio por unidad" que haga ambas cosas).
- **Otro producto:** Flujo "Devolución + venta nueva":
  1. Registrar devolución de los ítems a cambiar (con motivo).
  2. En la misma pantalla o en Ventas, registrar la venta del producto nuevo (puede ser con total a pagar 0 si el valor es igual, o diferencia a favor del cliente/de la tienda).
- **Nota de crédito:** Si el cliente no lleva el producto nuevo en el momento, registrar la devolución y emitir una "nota de crédito" (registro que permita aplicar ese monto en una futura compra). En una siguiente venta, al generar la factura, restar el monto de la nota de crédito del total.

---

## 7. Resumen de tareas futuras (prioridad sugerida)

| Prioridad | Tarea |
|-----------|--------|
| Alta | Tabla y flujo de **devoluciones** (por factura, con líneas y motivo). |
| Alta | Devolver **stock** al registrar una devolución. |
| Media | Tabla **reembolsos** y pantalla "Registrar reembolso" desde el detalle de factura o de devolución. |
| Media | En **productos**, campo opcional `fecha_caducidad` o tabla de lotes, y avisos en factura/detalle. |
| Baja | **Nota de crédito** para aplicar en futuras compras. |
| Baja | Flujo "Cambio de producto" guiado (devolución + venta nueva en un solo asistente). |

---

*Documento generado como guía de mejora para el módulo de facturación y postventa de VITA MANAGER.*
