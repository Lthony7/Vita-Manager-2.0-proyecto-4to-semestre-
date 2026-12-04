# Minimarket de demostración

`minimarket_la_esquina.sql` carga **una empresa y una sucursal**, 10 categorías, 5 proveedores, 20 clientes y 80 productos en el esquema PostgreSQL de TraceFlow. Los productos tienen SKU interno, unidad, costo, precio de venta, proveedor y mínimo de 10 unidades. El kardex registra una entrada inicial para cada producto con existencias; ocho empiezan agotados y otros muestran stock bajo.

## Uso

1. Verifica que la base de la aplicación esté migrada hasta `20261204_0017` y realiza un respaldo si vas a usar una base compartida.
2. Comprueba que exista **una sola empresa activa con exactamente tres propietarios activos**. El script copia sus membresías a la nueva empresa demo; no crea usuarios ni contraseñas. Si no existe esa configuración, la carga falla sin cambios.
3. Ejecuta el archivo completo en el editor SQL de Supabase o mediante `psql -v ON_ERROR_STOP=1 -f database/demo/minimarket_la_esquina.sql` conectado a la base PostgreSQL de la aplicación. No lo ejecutes contra `vita_manager_bd`, que corresponde al sistema de escritorio.
4. Cada propietario debe iniciar sesión de nuevo en TraceFlow, elegir **La Esquina Demo** y revisar Clientes, Catálogo e Inventario. Repetir el archivo no agrega duplicados: si la empresa demo ya existe, se omite toda la carga.

El script usa una única transacción. Si falta el usuario, el esquema no está actualizado o algún dato falla, no conserva una carga parcial. No cambia otras empresas ni sus registros. Para descartarlo, usa una base de prueba o un procedimiento de eliminación revisado para las relaciones existentes; no se incluye un borrado automático.

**Validación:** en un PostgreSQL 18 local temporal se aplicaron las migraciones hasta `0017` y se verificaron 80 productos y 72 entradas iniciales de kardex. La versión posterior, que vincula a los tres propietarios, se probó en Supabase dentro de una transacción con rollback: 3 membresías, 5 proveedores, 20 clientes y 80 productos; después del rollback la empresa seguía ausente. Se ejecutó entonces una única carga confirmada el 2026-12-04. Una consulta posterior comprobó 1 empresa, 1 sucursal, 3 propietarios, 10 categorías, 5 proveedores, 20 clientes, 80 productos, 72 movimientos, 56 artículos disponibles, 16 con stock bajo y 8 agotados. La API de Render respondió `ready` con base conectada y esquema actual.

## Alcance de los datos

Los nombres de clientes y proveedores son ficticios; sus RUC, cédulas, teléfonos y correos personales quedan vacíos. Los correos de proveedores usan el dominio reservado `example.com`. Los barrios y presentaciones son plausibles para un minimarket de Quito. Los precios en USD son **orientativos**, no cotizaciones vigentes, y los costos de compra son supuestos para el ejemplo. Como referencia puntual de mercado, Akí publica [arroz 1 kg](https://www.aki.com.ec/catalogo/arroz-blanco-macareno-la-original-1-kg-1784453), [azúcar 1 kg](https://www.aki.com.ec/catalogo/azucar-blanco-aki-1000-g-988174), [leche UHT 1 L](https://www.aki.com.ec/catalogo/leche-entera-uht-tetra-square-nutri-1000-ml-362059) y [huevos de 12 unidades](https://www.aki.com.ec/catalogo/huevos-grandes-indaves-x-12-uds-351721). Confirma los precios con proveedores reales antes de vender.

No se inventan ventas, compras, pagos, márgenes realizados ni movimientos de caja. Por ello el Home muestra existencias y alertas, pero sus gráficas de ventas seguirán en cero hasta que se registren operaciones reales o un conjunto de transacciones de prueba separado.

El kardex marca los movimientos como `demo_seed` y utiliza como responsable técnico al primer propietario activo de la empresa original. Esa atribución identifica la importación de prueba; no acredita una recepción física de mercancía por esa persona.

## Próximos datos útiles

- Códigos de barras verdaderos, marca, presentación y reglas tributarias verificadas para cada artículo.
- Lotes y fechas de vencimiento para lácteos, huevos y frescos; ubicación en percha o bodega.
- Mínimos por sucursal, plazo de reposición, múltiplos de pedido y contacto comercial verificado del proveedor.
- Precios de compra negociados, historial de cambios y términos de pago reales.
- Límites de crédito y preferencias de contacto de clientes, únicamente con consentimiento y datos correctos.
