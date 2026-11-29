"""
Exportaciones: exportar datos tabulares a PDF (reportlab) y Excel (openpyxl).
Uso: exportar_a_pdf(titulo, columnas, filas, ruta) y exportar_a_excel(columnas, filas, ruta).
"""
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def exportar_a_pdf(titulo, columnas, filas, ruta):
    """
    Exporta datos tabulares a un archivo PDF.

    :param titulo: Título del documento (str).
    :param columnas: Lista de nombres de columnas (encabezados), ej: ["Id", "Nombre", "Precio"].
    :param filas: Lista de filas; cada fila es una lista o tupla de valores, ej: [[1, "A", 10.5], [2, "B", 20.0]].
    :param ruta: Ruta del archivo PDF a generar, ej: "reportes/salida.pdf".
    :return: True si se generó correctamente, False en caso contrario.
    """
    try:
        doc = SimpleDocTemplate(
            ruta,
            pagesize=A4,
            rightMargin=1.5 * cm,
            leftMargin=1.5 * cm,
            topMargin=1.5 * cm,
            bottomMargin=1.5 * cm,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "CustomTitle",
            parent=styles["Heading1"],
            fontSize=14,
            spaceAfter=12,
        )
        story = [Paragraph(titulo, title_style), Spacer(1, 0.5 * cm)]

        # Tabla: primera fila = encabezados, resto = datos
        data = [list(columnas)]
        for fila in filas:
            data.append([_cell_str(x) for x in fila])

        tabla = Table(data, repeatRows=1)
        tabla.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4a90d9")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                    ("TOPPADDING", (0, 0), (-1, 0), 8),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                    ("TEXTCOLOR", (0, 1), (-1, -1), colors.black),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 1), (-1, -1), 9),
                    ("TOPPADDING", (0, 1), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f0f0")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        story.append(tabla)
        doc.build(story)
        return True
    except Exception:
        return False


def _cell_str(value):
    """Convierte un valor a string para celdas de tabla (evitar None y tipos no soportados)."""
    if value is None:
        return ""
    return str(value).strip()


def exportar_a_excel(columnas, filas, ruta, titulo=None):
    """
    Exporta datos tabulares a un archivo Excel (.xlsx) con formato profesional.

    :param columnas: Lista de nombres de columnas (encabezados), ej: ["Id", "Nombre", "Precio"].
    :param filas: Lista de filas; cada fila es una lista o tupla de valores, ej: [[1, "A", 10.5], [2, "B", 20.0]].
    :param ruta: Ruta del archivo Excel a generar, ej: "reportes/salida.xlsx".
    :param titulo: Título del reporte (opcional); si se indica, se coloca encima de la tabla con fecha de generación.
    :return: True si se generó correctamente, False en caso contrario.
    """
    try:
        from datetime import datetime
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = "Reporte"[:31]

        # Colores corporativos VITA MANAGER
        COLOR_HEADER = "1E3A5F"      # Azul oscuro
        COLOR_HEADER_TEXT = "FFFFFF"
        COLOR_ALT_ROW = "F8FAFC"      # Gris muy claro
        COLOR_BORDER = "CCCCCC"

        thin_border = Border(
            left=Side(style="thin", color=COLOR_BORDER),
            right=Side(style="thin", color=COLOR_BORDER),
            top=Side(style="thin", color=COLOR_BORDER),
            bottom=Side(style="thin", color=COLOR_BORDER),
        )
        header_fill = PatternFill(start_color=COLOR_HEADER, end_color=COLOR_HEADER, fill_type="solid")
        header_font = Font(bold=True, color=COLOR_HEADER_TEXT, size=11, name="Calibri")
        titulo_font = Font(bold=True, size=14, name="Calibri")
        fecha_font = Font(size=9, color="666666", name="Calibri")
        data_font = Font(size=10, name="Calibri")

        row_offset = 1
        if titulo:
            ncols = max(len(columnas), 1)
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncols)
            ws.cell(row=1, column=1, value=_cell_str(titulo))
            ws.cell(row=1, column=1).font = titulo_font
            ws.cell(row=1, column=1).alignment = Alignment(horizontal="left", vertical="center")
            ws.cell(row=2, column=1, value=f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
            ws.cell(row=2, column=1).font = fecha_font
            row_offset = 4

        # Encabezados
        header_row = row_offset
        for col_idx, nombre in enumerate(columnas, start=1):
            cell = ws.cell(row=header_row, column=col_idx, value=_cell_str(nombre))
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = thin_border

        # Datos
        for row_idx, fila in enumerate(filas, start=header_row + 1):
            for col_idx, valor in enumerate(fila, start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=_cell_value_excel(valor))
                cell.font = data_font
                cell.alignment = Alignment(vertical="center", horizontal="left")
                cell.border = thin_border
                if row_idx % 2 == 0:
                    cell.fill = PatternFill(start_color=COLOR_ALT_ROW, end_color=COLOR_ALT_ROW, fill_type="solid")

        # Autoajustar anchos de columna
        for col_idx in range(1, len(columnas) + 1):
            col_letter = get_column_letter(col_idx)
            max_len = 12
            for row in range(header_row, header_row + len(filas) + 1):
                cell_val = ws.cell(row=row, column=col_idx).value
                if cell_val is not None:
                    max_len = max(max_len, min(40, len(str(cell_val)) + 2))
            ws.column_dimensions[col_letter].width = max_len

        # Congelar fila de encabezados y título si existe
        ws.freeze_panes = ws.cell(row=header_row + 1, column=1)

        wb.save(ruta)
        return True
    except Exception:
        return False


def _cell_value_excel(value):
    """Devuelve el valor adecuado para una celda Excel (mantiene números si aplica)."""
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return value
    return str(value).strip()


def exportar_reporte_diario_excel(datos, observaciones, ruta, nombre_vendedor=""):
    """
    Exporta el Reporte Diario a Excel con formato fijo.
    datos: dict de reporte_diario_datos() (caja, ventas, cobros, etc.)
    observaciones: str con las notas del vendedor
    """
    try:
        from datetime import datetime
        from openpyxl import Workbook
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = "Reporte Diario"[:31]

        COLOR_HEADER = "1E3A5F"
        COLOR_HEADER_TEXT = "FFFFFF"
        COLOR_ALT = "F8FAFC"
        thin = Side(style="thin", color="CCCCCC")
        borde = Border(left=thin, right=thin, top=thin, bottom=thin)
        header_fill = PatternFill(start_color=COLOR_HEADER, end_color=COLOR_HEADER, fill_type="solid")
        header_font = Font(bold=True, color=COLOR_HEADER_TEXT, size=11)
        titulo_font = Font(bold=True, size=14)
        fila = 1

        # Título
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=4)
        ws.cell(row=1, column=1, value="REPORTE DIARIO - VITA MANAGER")
        ws.cell(row=1, column=1).font = titulo_font
        fila = 2

        # Fecha y vendedor
        fecha = datos.get("fecha")
        fecha_str = fecha.strftime("%d/%m/%Y") if hasattr(fecha, "strftime") else str(fecha)[:10]
        ws.cell(row=fila, column=1, value=f"Fecha: {fecha_str}")
        if nombre_vendedor:
            ws.cell(row=fila, column=2, value=f"Vendedor: {nombre_vendedor}")
        fila += 2

        # Caja
        caja = datos.get("caja", {})
        ws.cell(row=fila, column=1, value="CAJA").font = header_font
        ws.cell(row=fila, column=1).fill = header_fill
        fila += 1
        ws.cell(row=fila, column=1, value="Monto inicial")
        ws.cell(row=fila, column=2, value=float(caja.get("monto_inicial", 0)))
        fila += 1
        ws.cell(row=fila, column=1, value="Ingresos")
        ws.cell(row=fila, column=2, value=float(caja.get("ingresos", 0)))
        fila += 1
        ws.cell(row=fila, column=1, value="Egresos")
        ws.cell(row=fila, column=2, value=float(caja.get("egresos", 0)))
        fila += 1
        ws.cell(row=fila, column=1, value="Saldo final")
        ws.cell(row=fila, column=2, value=float(caja.get("saldo_final", 0)))
        fila += 2

        # Ventas (resumen + detalle)
        ventas = datos.get("ventas", {})
        ws.cell(row=fila, column=1, value=f"VENTAS ({ventas.get('cantidad_facturas', 0)} facturas | Total ${ventas.get('total', 0):.2f})").font = header_font
        ws.cell(row=fila, column=1).fill = header_fill
        fila += 1
        detalle_v = ventas.get("detalle", [])
        if detalle_v:
            ws.cell(row=fila, column=1, value="Código")
            ws.cell(row=fila, column=2, value="Cliente")
            ws.cell(row=fila, column=3, value="Total")
            ws.cell(row=fila, column=4, value="Fecha")
            fila += 1
            for x in detalle_v:
                ws.cell(row=fila, column=1, value=x.get("codigo", ""))
                ws.cell(row=fila, column=2, value=x.get("cliente", ""))
                ws.cell(row=fila, column=3, value=float(x.get("total", 0)))
                ws.cell(row=fila, column=4, value=x.get("fecha", ""))
                fila += 1
        fila += 1

        # Cobros (resumen + detalle)
        cobros = datos.get("cobros", {})
        ws.cell(row=fila, column=1, value=f"COBROS ({cobros.get('cantidad_abonos', 0)} abonos | Total ${cobros.get('total', 0):.2f})").font = header_font
        ws.cell(row=fila, column=1).fill = header_fill
        fila += 1
        detalle_c = cobros.get("detalle", [])
        if detalle_c:
            ws.cell(row=fila, column=1, value="Código")
            ws.cell(row=fila, column=2, value="Cliente")
            ws.cell(row=fila, column=3, value="Monto")
            ws.cell(row=fila, column=4, value="Factura")
            fila += 1
            for x in detalle_c:
                ws.cell(row=fila, column=1, value=x.get("codigo", ""))
                ws.cell(row=fila, column=2, value=x.get("cliente", ""))
                ws.cell(row=fila, column=3, value=float(x.get("monto", 0)))
                ws.cell(row=fila, column=4, value=x.get("factura", "—"))
                fila += 1
        fila += 1

        # Facturas pendientes (resumen + detalle)
        fp = datos.get("facturas_pendientes", {})
        ws.cell(row=fila, column=1, value=f"FACTURAS PENDIENTES ({fp.get('cantidad', 0)} | Saldo ${fp.get('total_saldo', 0):.2f})").font = header_font
        ws.cell(row=fila, column=1).fill = header_fill
        fila += 1
        detalle_fp = fp.get("detalle", [])
        if detalle_fp:
            ws.cell(row=fila, column=1, value="Código")
            ws.cell(row=fila, column=2, value="Cliente")
            ws.cell(row=fila, column=3, value="Total")
            ws.cell(row=fila, column=4, value="Abonado")
            ws.cell(row=fila, column=5, value="Saldo")
            fila += 1
            for x in detalle_fp:
                ws.cell(row=fila, column=1, value=x.get("codigo", ""))
                ws.cell(row=fila, column=2, value=x.get("cliente", ""))
                ws.cell(row=fila, column=3, value=float(x.get("total", 0)))
                ws.cell(row=fila, column=4, value=float(x.get("abonado", 0)))
                ws.cell(row=fila, column=5, value=float(x.get("saldo", 0)))
                fila += 1
        fila += 1

        # Movimientos
        movs = datos.get("movimientos", [])
        if movs:
            ws.cell(row=fila, column=1, value="MOVIMIENTOS DEL DÍA").font = header_font
            ws.cell(row=fila, column=1).fill = header_fill
            fila += 1
            ws.cell(row=fila, column=1, value="Tipo")
            ws.cell(row=fila, column=2, value="Concepto")
            ws.cell(row=fila, column=3, value="Monto")
            fila += 1
            for m in movs:
                ws.cell(row=fila, column=1, value=m.get("tipo", ""))
                ws.cell(row=fila, column=2, value=m.get("concepto", ""))
                ws.cell(row=fila, column=3, value=float(m.get("monto", 0)))
                fila += 1
            fila += 1

        # Abonos por cliente
        abonos_cli = datos.get("abonos_por_cliente", [])
        if abonos_cli:
            ws.cell(row=fila, column=1, value="COBROS POR CLIENTE").font = header_font
            ws.cell(row=fila, column=1).fill = header_fill
            fila += 1
            for a in abonos_cli:
                ws.cell(row=fila, column=1, value=a.get("cliente", ""))
                ws.cell(row=fila, column=2, value=float(a.get("monto", 0)))
                fila += 1
            fila += 1

        # Observaciones (campo manual del vendedor)
        ws.cell(row=fila, column=1, value="OBSERVACIONES / NOTAS DEL DÍA").font = header_font
        ws.cell(row=fila, column=1).fill = header_fill
        fila += 1
        obs = (observaciones or "").strip()
        ws.cell(row=fila, column=1, value=obs if obs else "(Sin observaciones)")
        ws.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=4)
        ws.cell(row=fila, column=1).alignment = Alignment(wrap_text=True, vertical="top")
        fila += 2

        ws.cell(row=fila, column=1, value=f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        ws.cell(row=fila, column=1).font = Font(size=9, color="666666")

        for col in range(1, 5):
            ws.column_dimensions[get_column_letter(col)].width = 18
        wb.save(ruta)
        return True
    except Exception:
        return False
