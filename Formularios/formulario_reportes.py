import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, timedelta
from Util.paleta import PALETA_TRACEFLOW
from Util.config_app import get_umbral_stock_bajo
from Modulo.Reportes import Reportes

try:
    from Util.Exportaciones import exportar_a_pdf, exportar_a_excel, exportar_reporte_diario_excel
    EXPORT_DISPONIBLE = True
except ImportError:
    EXPORT_DISPONIBLE = False
    exportar_a_pdf = exportar_a_excel = exportar_reporte_diario_excel = None


class ReportesView(tk.Frame):
    def __init__(self, parent, rol_actual=None, palette=None, id_usuario=None, usuario_id=None, usuario_nombre=None):
        super().__init__(parent)
        self.pack(fill="both", expand=True)

        # Sincronización de ID para evitar errores de argumentos inesperados
        self.id_usuario = id_usuario if id_usuario is not None else usuario_id
        self.usuario_nombre = usuario_nombre or ""
        self.rol_actual = (rol_actual or "").strip().lower()
        self.modelo_reportes = Reportes()

        palette = palette or PALETA_TRACEFLOW
        self.COL_BG = palette.get("COL_BG", "#f8fafc")
        self.COL_PANEL = palette.get("COL_PANEL", "#ffffff")
        self.COL_CARD = palette.get("COL_CARD", "#ffffff")
        self.COL_TEXT = palette.get("COL_TEXT", "#1e293b")
        self.COL_MUTED = palette.get("COL_MUTED", "#64748b")
        self.COL_BTN = palette.get("COL_BTN", "#00ced1")

        self.configure(bg=self.COL_BG)
        self._build_ui()

    def _build_ui(self):
        """Construye la interfaz con botones vinculados a sus funciones."""
        header = tk.Frame(self, bg=self.COL_PANEL, padx=20, pady=15, borderwidth=1, relief="flat")
        header.pack(fill="x")

        tk.Label(header, text="Centro de Inteligencia y Reportes", bg=self.COL_PANEL,
                 fg=self.COL_TEXT, font=("Segoe UI", 16, "bold")).pack(anchor="w")

        body = tk.Frame(self, bg=self.COL_BG, padx=20, pady=20)
        body.pack(fill="both", expand=True)

        # Barra Lateral de Navegación
        menu_panel = tk.Frame(body, bg=self.COL_BG, width=200)
        menu_panel.pack(side="left", fill="y", padx=(0, 20))

        btn_style = {"bg": self.COL_BTN, "fg": "white", "font": ("Segoe UI", 10, "bold"),
                     "relief": "flat", "cursor": "hand2", "pady": 10, "anchor": "w", "padx": 15}

        # Vinculación de funciones a botones
        if self.rol_actual != "bodega":
            tk.Button(menu_panel, text="📋 Reporte Diario", command=self._gen_reporte_diario, **btn_style).pack(
                fill="x", pady=5)
            tk.Button(menu_panel, text="📊 Ventas Generales", command=self._gen_ventas_generales, **btn_style).pack(
                fill="x", pady=5)

            if self.id_usuario:
                tk.Button(menu_panel, text="👤 Mis Ventas", command=self._gen_mis_ventas, **btn_style).pack(fill="x",
                                                                                                           pady=5)

            tk.Button(menu_panel, text="👥 Ranking Clientes", command=self._gen_clientes, **btn_style).pack(fill="x",
                                                                                                           pady=5)

        tk.Button(menu_panel, text="📦 Top Productos", command=self._gen_top_productos, **btn_style).pack(fill="x",
                                                                                                         pady=5)
        tk.Button(menu_panel, text="📉 Alerta de Stock", command=self._gen_stock, **btn_style).pack(fill="x", pady=5)

        self.chart_frame = tk.Frame(body, bg=self.COL_CARD, relief="flat")
        self.chart_frame.pack(side="right", fill="both", expand=True)
        self._grafico_resumen()

    # --- LÓGICA DE FUNCIONES PARA BOTONES ---

    def _gen_reporte_diario(self):
        """Abre el formulario de Reporte Diario: datos fijos del sistema + observaciones del vendedor."""
        win = tk.Toplevel(self)
        win.title("Reporte Diario")
        win.geometry("640x720")
        win.minsize(520, 520)
        win.transient(self.winfo_toplevel())
        win.configure(bg=self.COL_BG)

        # Frame principal con scroll
        outer = tk.Frame(win, bg=self.COL_BG)
        outer.pack(fill="both", expand=True)
        outer.grid_rowconfigure(1, weight=1)
        outer.grid_columnconfigure(0, weight=1)

        # Header fijo (título + fecha)
        f_header = tk.Frame(outer, bg=self.COL_BG, padx=20, pady=16)
        f_header.grid(row=0, column=0, sticky="ew")
        f_header.grid_columnconfigure(0, weight=1)
        tk.Label(f_header, text="Reporte Diario", font=("Segoe UI", 14, "bold"),
                 bg=self.COL_BG, fg=self.COL_TEXT).grid(row=0, column=0, sticky="w", pady=(0, 8))
        f_fecha = tk.Frame(f_header, bg=self.COL_BG)
        f_fecha.grid(row=1, column=0, sticky="w")
        tk.Label(f_fecha, text="Fecha:", bg=self.COL_BG, fg=self.COL_MUTED, font=("Segoe UI", 9), width=10, anchor="w").pack(side="left")
        var_fecha = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        ent_fecha = tk.Entry(f_fecha, textvariable=var_fecha, width=12, font=("Segoe UI", 10))
        ent_fecha.pack(side="left", padx=(0, 8))
        tk.Label(f_header, text="Ingrese la fecha y haga clic en Buscar para ver el reporte del día.",
                 bg=self.COL_BG, fg=self.COL_MUTED, font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", pady=(4, 0))

        # Área con scroll
        f_scroll = tk.Frame(outer, bg=self.COL_BG)
        f_scroll.grid(row=1, column=0, sticky="nsew")
        f_scroll.grid_columnconfigure(0, weight=1)
        f_scroll.grid_rowconfigure(0, weight=1)

        canvas = tk.Canvas(f_scroll, bg=self.COL_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(f_scroll, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        f_main = tk.Frame(canvas, bg=self.COL_BG, padx=20, pady=20)
        card_id = canvas.create_window(0, 0, window=f_main, anchor="nw")

        def _on_canvas_configure(e):
            canvas.itemconfig(card_id, width=e.width)
        def _on_frame_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
        def _on_mousewheel(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        canvas.bind("<Configure>", _on_canvas_configure)
        f_main.bind("<Configure>", _on_frame_configure)
        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _on_mousewheel))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

        # Datos automáticos (lista estructurada)
        datos_frame = tk.LabelFrame(f_main, text="  Datos del día (automáticos)  ", bg=self.COL_CARD,
                                    font=("Segoe UI", 10, "bold"), fg=self.COL_TEXT, padx=16, pady=14)
        datos_frame.pack(fill="x", pady=(0, 12))
        datos_frame.grid_columnconfigure(1, weight=1)

        # Contenedor para los items de la lista (se actualiza al cargar)
        lista_container = tk.Frame(datos_frame, bg=self.COL_CARD)
        lista_container.pack(fill="x")
        lista_container.grid_columnconfigure(0, weight=1)
        lista_container.grid_columnconfigure(1, weight=1)

        def _crear_tabla_detalle(parent, columnas, anchos, filas, altura=5):
            """Crea una Treeview con scroll para mostrar detalle."""
            f = tk.Frame(parent, bg=self.COL_CARD)
            f.pack(fill="x", pady=(4, 8))
            f.grid_columnconfigure(0, weight=1)
            tree = ttk.Treeview(f, columns=columnas, show="headings", height=altura)
            scroll = ttk.Scrollbar(f, orient="vertical", command=tree.yview)
            tree.configure(yscrollcommand=scroll.set)
            tree.grid(row=0, column=0, sticky="nsew")
            scroll.grid(row=0, column=1, sticky="ns")
            for c, a in zip(columnas, anchos):
                tree.heading(c, text=c)
                tree.column(c, width=a)
            for r in filas:
                tree.insert("", "end", values=r)
            return tree

        def _cargar_datos():
            try:
                f = date.fromisoformat(var_fecha.get().strip())
            except ValueError:
                messagebox.showwarning("Fecha", "Ingrese una fecha válida (AAAA-MM-DD).", parent=win)
                return
            d = self.modelo_reportes.reporte_diario_datos(f)
            win._datos_reporte = d

            for w in lista_container.winfo_children():
                w.destroy()

            c = d.get("caja", {})
            v = d.get("ventas", {})
            cb = d.get("cobros", {})
            fp = d.get("facturas_pendientes", {})
            movs = d.get("movimientos", [])

            # --- CAJA ---
            f_caja = tk.LabelFrame(lista_container, text="  Caja  ", bg=self.COL_CARD, font=("Segoe UI", 10, "bold"),
                                   fg=self.COL_TEXT, padx=12, pady=10)
            f_caja.pack(fill="x", pady=(0, 12))
            f_caja.grid_columnconfigure(1, weight=1)
            for i, (k, lbl) in enumerate([("monto_inicial", "Monto inicial"), ("ingresos", "Ingresos"),
                                          ("egresos", "Egresos"), ("saldo_final", "Saldo final")]):
                tk.Label(f_caja, text=f"{lbl}:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).grid(row=i, column=0, sticky="w", padx=(0, 12))
                tk.Label(f_caja, text=f"${c.get(k, 0):.2f}", bg=self.COL_CARD, fg=self.COL_TEXT, font=("Segoe UI", 10, "bold")).grid(row=i, column=1, sticky="e")

            # --- MOVIMIENTOS ---
            if movs:
                f_mov = tk.LabelFrame(lista_container, text="  Movimientos de caja  ", bg=self.COL_CARD,
                                     font=("Segoe UI", 10, "bold"), fg=self.COL_TEXT, padx=12, pady=10)
                f_mov.pack(fill="x", pady=(0, 12))
                filas_mov = [(m.get("tipo", ""), m.get("concepto", ""), f"${m.get('monto', 0):.2f}") for m in movs]
                _crear_tabla_detalle(f_mov, ("Tipo", "Concepto", "Monto"), (80, 220, 90), filas_mov, 4)

            # --- VENTAS ---
            f_ventas = tk.LabelFrame(lista_container, text=f"  Ventas ({v.get('cantidad_facturas', 0)} facturas | Total ${v.get('total', 0):.2f})  ",
                                     bg=self.COL_CARD, font=("Segoe UI", 10, "bold"), fg=self.COL_TEXT, padx=12, pady=10)
            f_ventas.pack(fill="x", pady=(0, 12))
            detalle_v = v.get("detalle", [])
            filas_v = [(x["codigo"], x["cliente"], f"${x['total']:.2f}", x.get("fecha", "")[:16]) for x in detalle_v]
            _crear_tabla_detalle(f_ventas, ("Código", "Cliente", "Total", "Fecha"), (120, 180, 90, 140), filas_v, 5)

            # --- COBROS ---
            f_cobros = tk.LabelFrame(lista_container, text=f"  Cobros ({cb.get('cantidad_abonos', 0)} abonos | Total ${cb.get('total', 0):.2f})  ",
                                     bg=self.COL_CARD, font=("Segoe UI", 10, "bold"), fg=self.COL_TEXT, padx=12, pady=10)
            f_cobros.pack(fill="x", pady=(0, 12))
            detalle_c = cb.get("detalle", [])
            filas_c = [(x["codigo"], x["cliente"], f"${x['monto']:.2f}", x.get("factura", "—")) for x in detalle_c]
            _crear_tabla_detalle(f_cobros, ("Código", "Cliente", "Monto", "Factura"), (120, 180, 90, 120), filas_c, 5)

            # --- FACTURAS PENDIENTES ---
            f_pend = tk.LabelFrame(lista_container, text=f"  Facturas pendientes ({fp.get('cantidad', 0)} | Saldo ${fp.get('total_saldo', 0):.2f})  ",
                                   bg=self.COL_CARD, font=("Segoe UI", 10, "bold"), fg=self.COL_TEXT, padx=12, pady=10)
            f_pend.pack(fill="x", pady=(0, 12))
            detalle_fp = fp.get("detalle", [])
            filas_fp = [(x["codigo"], x["cliente"], f"${x['total']:.2f}", f"${x['abonado']:.2f}", f"${x['saldo']:.2f}") for x in detalle_fp]
            _crear_tabla_detalle(f_pend, ("Código", "Cliente", "Total", "Abonado", "Saldo"), (120, 160, 85, 85, 90), filas_fp, 5)

        btn_buscar = tk.Button(f_main, text="Buscar reporte", command=_cargar_datos, bg=self.COL_BTN, fg="white",
                 font=("Segoe UI", 10, "bold"), relief="flat", cursor="hand2", padx=16, pady=6)
        btn_buscar.pack(anchor="w", pady=(0, 12))
        ent_fecha.bind("<Return>", lambda e: _cargar_datos())
        _cargar_datos()

        # Observaciones (campo manual)
        obs_frame = tk.LabelFrame(f_main, text="  Observaciones / Notas del día (completar)  ",
                                 bg=self.COL_CARD, font=("Segoe UI", 10, "bold"), fg=self.COL_TEXT, padx=12, pady=10)
        obs_frame.pack(fill="both", expand=True, pady=(0, 12))
        txt_obs = tk.Text(obs_frame, height=6, width=55, font=("Segoe UI", 10), wrap="word", relief="flat", padx=8, pady=8)
        txt_obs.pack(fill="both", expand=True)
        placeholder = "Ej: incidencias, clientes visitados, productos más vendidos, etc."
        txt_obs.insert("1.0", placeholder)
        txt_obs.config(fg=self.COL_MUTED)

        def _on_focus_in_obs(e):
            if txt_obs.get("1.0", "end").strip() == placeholder:
                txt_obs.delete("1.0", "end")
                txt_obs.config(fg=self.COL_TEXT)

        def _on_focus_out_obs(e):
            if not txt_obs.get("1.0", "end").strip():
                txt_obs.insert("1.0", placeholder)
                txt_obs.config(fg=self.COL_MUTED)

        txt_obs.bind("<FocusIn>", _on_focus_in_obs)
        txt_obs.bind("<FocusOut>", _on_focus_out_obs)

        # Footer fijo (botones siempre visibles)
        f_footer = tk.Frame(outer, bg=self.COL_BG, padx=20, pady=16)
        f_footer.grid(row=2, column=0, sticky="ew")
        f_footer.grid_columnconfigure(0, weight=1)

        def _exportar():
            if not EXPORT_DISPONIBLE or exportar_reporte_diario_excel is None:
                messagebox.showwarning("Exportar", "No está disponible la exportación a Excel.", parent=win)
                return
            datos = getattr(win, "_datos_reporte", None)
            if not datos:
                _cargar_datos()
                datos = getattr(win, "_datos_reporte", None)
            obs = txt_obs.get("1.0", "end").strip()
            if obs == placeholder:
                obs = ""
            from tkinter import filedialog
            ruta = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[("Excel", "*.xlsx")],
                initialfile=f"Reporte_Diario_{var_fecha.get().replace('-', '')}.xlsx",
            )
            if not ruta:
                return
            nombre_vendedor = getattr(self, "usuario_nombre", "") or ""
            ok = exportar_reporte_diario_excel(datos, obs, ruta, nombre_vendedor)
            messagebox.showinfo("Exportar", "Reporte exportado correctamente." if ok else "No se pudo exportar.", parent=win)
            if ok:
                win.destroy()

        tk.Button(f_footer, text="📥 Generar y exportar Excel", command=_exportar,
                 bg=self.COL_BTN, fg="white", font=("Segoe UI", 10, "bold"), relief="flat", cursor="hand2", padx=16, pady=8).pack(side="right")
        tk.Button(f_footer, text="Cerrar", command=win.destroy, bg=self.COL_MUTED, fg="white",
                 font=("Segoe UI", 9), relief="flat", cursor="hand2", padx=12, pady=6).pack(side="right", padx=(0, 8))

    def _gen_ventas_generales(self):
        """Muestra ventas totales de los últimos 30 días."""
        desde = date.today() - timedelta(days=30)
        hasta = date.today()
        filas = self.modelo_reportes.ventas_por_rango_fechas(desde, hasta)
        datos = []
        for r in filas:
            fec = r[0]
            fec_txt = fec.strftime("%d/%m/%Y") if hasattr(fec, "strftime") else str(fec)[:10]
            datos.append((fec_txt, r[1], r[2], r[3], f"${float(r[4]):.2f}"))
        self._ventana_resultados("Reporte de Ventas Generales",
                                 ("Fecha", "Cliente", "Producto", "Cant.", "Total"), datos)

    def _gen_mis_ventas(self):
        """Filtra facturas por el id_usuario en sesión."""
        if not self.id_usuario:
            messagebox.showwarning("Aviso", "No hay un ID de usuario activo.")
            return
        filas = self.modelo_reportes.facturas_por_vendedor(self.id_usuario)
        datos = []
        for r in filas:
            fec = r[2]
            fec_txt = fec.strftime("%d/%m/%Y") if hasattr(fec, "strftime") else str(fec)[:10]
            datos.append((r[0], r[1], fec_txt, f"${float(r[3]):.2f}", r[4] or ""))
        self._ventana_resultados("Mi Historial de Facturación",
                                 ("Código", "Cliente", "Fecha", "Total", "Estado"), datos)

    def _gen_clientes(self):
        """Lista el ranking basado en id_cliente descriptivo."""
        filas = self.modelo_reportes.clientes_frecuentes()
        datos = [(r[0], f"{r[1] or ''} {r[2] or ''}".strip() or "—", r[3]) for r in filas]
        self._ventana_resultados("Ranking de Clientes", ("ID Cliente", "Nombre", "Compras"), datos)

    def _gen_top_productos(self):
        """Muestra productos más vendidos usando id_producto."""
        filas = self.modelo_reportes.productos_mas_vendidos(limite=10)
        self._ventana_resultados("Top 10 Productos Más Vendidos", ("Producto", "Cantidad"), filas)

    def _gen_stock(self):
        """Alerta de inventario con colores según umbral dinámico."""
        filas = self.modelo_reportes.listar_todos_productos_stock()
        u = get_umbral_stock_bajo() or 20
        datos = []
        for r in filas:
            stock_val = int(r[2])
            # Clasificación por etiquetas para colorización
            estado = "Excelente" if stock_val >= 100 else ("Suficiente" if stock_val >= u else "BAJO STOCK")
            tag = "verde" if stock_val >= 100 else ("amarillo" if stock_val >= u else "rojo")
            datos.append((r[0], r[1], stock_val, f"${float(r[3]):.2f}", estado, tag))
        self._ventana_stock_colorizada("Estado de Inventario", ("ID", "Producto", "Stock", "Precio", "Estado"), datos)

    # --- COMPONENTES VISUALES ---

    def _grafico_resumen(self):
        """Gráfico de barras con Top 5 productos vendidos. Placeholder si no hay datos o matplotlib."""
        # Limpiar contenido previo
        for w in self.chart_frame.winfo_children():
            w.destroy()

        try:
            import matplotlib
            matplotlib.use("TkAgg")
            import matplotlib.pyplot as plt
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

            filas = self.modelo_reportes.productos_mas_vendidos(limite=5)
            if not filas:
                tk.Label(self.chart_frame, text="Sin datos de ventas aún.\nRegistre facturas para ver el Top Productos.",
                         bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 11)).pack(expand=True, pady=80)
                return

            fig, ax = plt.subplots(figsize=(5, 3.5), dpi=100, facecolor="#f0fdf4")
            fig.patch.set_facecolor("#f0fdf4")
            labels = [str(r[0])[:15] + ("…" if len(str(r[0])) > 15 else "") for r in filas]
            valores = [r[1] for r in filas]
            bars = ax.barh(range(len(labels)), valores, color=self.COL_BTN, height=0.5, edgecolor="white", linewidth=1)
            ax.set_yticks(range(len(labels)))
            ax.set_yticklabels(labels, fontsize=9)
            ax.set_xlabel("Cantidad vendida", fontsize=9)
            ax.set_title("Top 5 Productos Más Vendidos", fontsize=11, fontweight="bold")
            ax.set_facecolor("#f0fdf4")
            for spine in ax.spines.values():
                spine.set_visible(False)
            fig.tight_layout(pad=1.2)
            canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
            self.chart_frame._fig = fig
            self.chart_frame._canvas = canvas
        except ImportError:
            tk.Label(self.chart_frame, text="Instale matplotlib para ver gráficos:\npip install matplotlib",
                     bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(expand=True, pady=80)
        except Exception as e:
            tk.Label(self.chart_frame, text=f"Gráfico no disponible\n({e})",
                     bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(expand=True, pady=80)

    def _ventana_resultados(self, titulo, columnas, filas):
        win = tk.Toplevel(self)
        win.title(titulo)
        win.geometry("800x450")

        f_tabla = tk.Frame(win)
        f_tabla.pack(fill="both", expand=True, padx=10, pady=10)

        if not filas:
            tk.Label(f_tabla, text="No hay datos para mostrar.", fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(
                expand=True, pady=40)
        else:
            scroll_y = ttk.Scrollbar(f_tabla)
            scroll_y.pack(side="right", fill="y")
            tree = ttk.Treeview(f_tabla, columns=columnas, show="headings", yscrollcommand=scroll_y.set)
            scroll_y.config(command=tree.yview)
            for c in columnas:
                tree.heading(c, text=c)
                tree.column(c, width=120)
            for r in filas:
                tree.insert("", "end", values=r)
            tree.pack(fill="both", expand=True)

        def _exportar_excel():
            if not EXPORT_DISPONIBLE:
                messagebox.showwarning("Exportar", "Los módulos de exportación (openpyxl) no están instalados.")
                return
            ok = exportar_a_excel(columnas, filas, f"{titulo}.xlsx")
            messagebox.showinfo("Exportar", "Se exportó correctamente." if ok else "No se pudo exportar el archivo.")

        def _exportar_pdf():
            if not EXPORT_DISPONIBLE:
                messagebox.showwarning("Exportar", "Los módulos de exportación (reportlab) no están instalados.")
                return
            ok = exportar_a_pdf(titulo, columnas, filas, f"{titulo}.pdf")
            messagebox.showinfo("Exportar", "Se exportó correctamente." if ok else "No se pudo exportar el archivo.")

        f_btns = tk.Frame(win)
        f_btns.pack(fill="x", pady=5)
        btn_excel = tk.Button(f_btns, text="📥 Exportar Excel", command=_exportar_excel)
        btn_pdf = tk.Button(f_btns, text="📄 PDF", command=_exportar_pdf)
        btn_excel.pack(side="right", padx=10)
        btn_pdf.pack(side="right")
        if not filas:
            btn_excel.config(state="disabled")
            btn_pdf.config(state="disabled")

    def _ventana_stock_colorizada(self, titulo, columnas, datos):
        win = tk.Toplevel(self)
        win.title(titulo)
        win.geometry("850x500")

        f_tabla = tk.Frame(win)
        f_tabla.pack(fill="both", expand=True, padx=10, pady=10)

        if not datos:
            tk.Label(f_tabla, text="No hay productos en inventario.", fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(
                expand=True, pady=40)
        else:
            scroll_y = ttk.Scrollbar(f_tabla)
            scroll_y.pack(side="right", fill="y")
            tree = ttk.Treeview(f_tabla, columns=columnas, show="headings", yscrollcommand=scroll_y.set)
            scroll_y.config(command=tree.yview)
            tree.tag_configure("rojo", background="#fee2e2")
            tree.tag_configure("amarillo", background="#fef9c3")
            tree.tag_configure("verde", background="#dcfce7")
            for c in columnas:
                tree.heading(c, text=c)
                tree.column(c, width=100)
            for r in datos:
                tree.insert("", "end", values=r[:5], tags=(r[5],))
            tree.pack(fill="both", expand=True)

        def _exportar_excel():
            if not EXPORT_DISPONIBLE:
                messagebox.showwarning("Exportar", "Los módulos de exportación (openpyxl) no están instalados.")
                return
            filas = [r[:5] for r in datos]
            ok = exportar_a_excel(columnas, filas, f"{titulo}.xlsx")
            messagebox.showinfo("Exportar", "Se exportó correctamente." if ok else "No se pudo exportar el archivo.")

        def _exportar_pdf():
            if not EXPORT_DISPONIBLE:
                messagebox.showwarning("Exportar", "Los módulos de exportación (reportlab) no están instalados.")
                return
            filas = [r[:5] for r in datos]
            ok = exportar_a_pdf(titulo, columnas, filas, f"{titulo}.pdf")
            messagebox.showinfo("Exportar", "Se exportó correctamente." if ok else "No se pudo exportar el archivo.")

        f_btns = tk.Frame(win)
        f_btns.pack(fill="x", pady=5)
        btn_excel = tk.Button(f_btns, text="📥 Exportar Excel", command=_exportar_excel)
        btn_pdf = tk.Button(f_btns, text="📄 PDF", command=_exportar_pdf)
        btn_excel.pack(side="right", padx=10)
        btn_pdf.pack(side="right")
        if not datos:
            btn_excel.config(state="disabled")
            btn_pdf.config(state="disabled")