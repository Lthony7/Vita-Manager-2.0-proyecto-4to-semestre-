"""
Módulo de Caja - Interfaz profesional.
Control de apertura/cierre diario, movimientos (ingresos/egresos) e historial.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime
from Util.paleta import PALETA_TRACEFLOW
from Modulo.Caja import Caja


CONCEPTOS_EGRESO = [
    "Compras", "Servicios", "Alquiler", "Transporte", "Materiales",
    "Mantenimiento", "Pagos varios", "Otros"
]

CONCEPTOS_INGRESO = [
    "Venta contado", "Depósito", "Abono manual", "Devolución",
    "Ajuste positivo", "Otros ingresos"
]


class CajaView(tk.Frame):
    def __init__(self, parent, rol_actual=None, palette=None, id_usuario=None, usuario_id=None):
        super().__init__(parent)
        self.pack(fill="both", expand=True)

        self.id_usuario = id_usuario if id_usuario is not None else (usuario_id if usuario_id is not None else 1)
        self.rol_actual = rol_actual

        palette = palette or PALETA_TRACEFLOW
        self.COL_BG = palette.get("COL_BG", "#f0fdf4")
        self.COL_CARD = palette.get("COL_CARD", "#ffffff")
        self.COL_PANEL = palette.get("COL_PANEL", "#ecfdf5")
        self.COL_TEXT = palette.get("COL_TEXT", "#1e293b")
        self.COL_MUTED = palette.get("COL_MUTED", "#64748b")
        self.COL_BTN = palette.get("COL_BTN", "#059669")
        self.COL_SUCCESS = "#059669"
        self.COL_DANGER = "#dc2626"
        self.COL_WARNING = "#d97706"

        self.modelo_caja = Caja()
        self.caja_actual = None

        self.var_monto_inicial = tk.StringVar(value="")
        self.var_concepto_egreso = tk.StringVar()
        self.var_monto_egreso = tk.StringVar()
        self.var_concepto_ingreso = tk.StringVar()
        self.var_monto_ingreso = tk.StringVar()
        self.var_observacion_ingreso = tk.StringVar()

        self.configure(bg=self.COL_BG)
        self._build_ui()
        self._actualizar_estado()

    def _build_ui(self):
        """Interfaz profesional del módulo de caja."""
        outer = tk.Frame(self, bg=self.COL_BG)
        outer.pack(fill="both", expand=True)
        outer.grid_rowconfigure(1, weight=1)
        outer.grid_columnconfigure(0, weight=1)

        # --- HEADER FIJO: Título, fecha y estado (no se desplaza) ---
        header = tk.Frame(outer, bg=self.COL_PANEL, padx=20, pady=16, relief="flat", highlightthickness=1, highlightbackground="#a7f3d0")
        header.grid(row=0, column=0, sticky="ew", padx=0, pady=(0, 0))
        header.grid_columnconfigure(0, weight=1)

        tk.Label(header, text="Control de Caja Diaria", font=("Segoe UI", 16, "bold"),
                 bg=self.COL_PANEL, fg=self.COL_TEXT).grid(row=0, column=0, sticky="w")
        tk.Label(header, text=f"Fecha: {date.today().strftime('%d/%m/%Y')}",
                 bg=self.COL_PANEL, fg=self.COL_MUTED, font=("Segoe UI", 10)).grid(row=1, column=0, sticky="w", pady=(4, 0))

        self.lbl_estado = tk.Label(header, text="CERRADA", font=("Segoe UI", 12, "bold"),
                                   bg=self.COL_PANEL, fg=self.COL_MUTED, padx=12, pady=4)
        self.lbl_estado.grid(row=0, column=1, rowspan=2, sticky="e")

        # --- ÁREA CON SCROLL (todo lo que se desplaza) ---
        frame_scroll = tk.Frame(outer, bg=self.COL_BG)
        frame_scroll.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)

        canvas = tk.Canvas(frame_scroll, bg=self.COL_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(frame_scroll, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        container = tk.Frame(canvas, bg=self.COL_BG, padx=24, pady=20)
        self._card_id = canvas.create_window(0, 0, window=container, anchor="nw")

        def _on_canvas_configure(event):
            canvas.itemconfig(self._card_id, width=event.width)
        def _on_container_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind("<Configure>", _on_canvas_configure)
        container.bind("<Configure>", _on_container_configure)
        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _on_mousewheel))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

        # --- PANEL PRINCIPAL: Apertura | Resumen | Movimientos ---
        top_row = tk.Frame(container, bg=self.COL_BG)
        top_row.pack(fill="x", pady=(0, 16))
        top_row.grid_columnconfigure(0, weight=1)
        top_row.grid_columnconfigure(1, weight=1)

        # Card Apertura (monto inicial mitad de ancho, Cerrar Caja al lado de Abrir Caja)
        f_apertura = tk.LabelFrame(top_row, text="  Apertura  ", bg=self.COL_CARD, font=("Segoe UI", 10, "bold"),
                                   fg=self.COL_TEXT, padx=16, pady=14, relief="solid", bd=1)
        f_apertura.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(f_apertura, text="Monto Inicial ($)", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.ent_monto_ini = tk.Entry(f_apertura, textvariable=self.var_monto_inicial, width=7, font=("Segoe UI", 11))
        self.ent_monto_ini.grid(row=1, column=0, sticky="w", pady=(0, 12))
        f_btn_apertura = tk.Frame(f_apertura, bg=self.COL_CARD)
        f_btn_apertura.grid(row=2, column=0, sticky="w")
        self.btn_abrir = tk.Button(f_btn_apertura, text="Abrir Caja", command=self._abrir_caja,
                                   bg=self.COL_SUCCESS, fg="white", font=("Segoe UI", 10, "bold"), relief="flat", cursor="hand2", pady=8, padx=12)
        self.btn_abrir.pack(side="left", padx=(0, 8))
        self.btn_cerrar = tk.Button(f_btn_apertura, text="Cerrar Caja", command=self._cerrar_caja,
                                    bg=self.COL_DANGER, fg="white", font=("Segoe UI", 10, "bold"), relief="flat", padx=12, pady=8, cursor="hand2")
        self.btn_cerrar.pack(side="left")
        f_apertura.grid_columnconfigure(0, weight=1)

        # Card Resumen
        f_totales = tk.LabelFrame(top_row, text="  Resumen de Efectivo  ", bg=self.COL_CARD, font=("Segoe UI", 10, "bold"),
                                  fg=self.COL_TEXT, padx=16, pady=14, relief="solid", bd=1)
        f_totales.grid(row=0, column=1, sticky="nsew", padx=5)
        self.lbl_monto_inicial = tk.Label(f_totales, text="Monto inicial: $0.00", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10))
        self.lbl_monto_inicial.pack(anchor="w")
        self.lbl_ingresos = tk.Label(f_totales, text="Ingresos: $0.00", fg=self.COL_SUCCESS, bg=self.COL_CARD, font=("Segoe UI", 11))
        self.lbl_ingresos.pack(anchor="w", pady=(4, 0))
        self.lbl_egresos = tk.Label(f_totales, text="Egresos: $0.00", fg=self.COL_DANGER, bg=self.COL_CARD, font=("Segoe UI", 11))
        self.lbl_egresos.pack(anchor="w", pady=(4, 0))
        self.lbl_caja_actual = tk.Label(f_totales, text="Saldo Actual: $0.00", font=("Segoe UI", 13, "bold"),
                                        bg=self.COL_CARD, fg=self.COL_TEXT)
        self.lbl_caja_actual.pack(anchor="w", pady=(8, 0))

        # --- TABLA DE MOVIMIENTOS ---
        f_tabla = tk.LabelFrame(container, text="  Movimientos del Día  ", bg=self.COL_CARD, font=("Segoe UI", 10, "bold"),
                                fg=self.COL_TEXT, padx=12, pady=12, relief="solid", bd=1)
        f_tabla.pack(fill="both", expand=True, pady=(0, 16))
        f_tabla.grid_rowconfigure(0, weight=1)
        f_tabla.grid_columnconfigure(0, weight=1)

        frame_tree = tk.Frame(f_tabla, bg=self.COL_CARD)
        frame_tree.grid(row=0, column=0, sticky="nsew")
        frame_tree.grid_rowconfigure(0, weight=1)
        frame_tree.grid_columnconfigure(0, weight=1)

        self.tree_mov = ttk.Treeview(frame_tree, columns=("id", "tipo", "concepto", "monto", "fecha"), show="headings", height=10)
        scroll = ttk.Scrollbar(frame_tree, orient="vertical", command=self.tree_mov.yview)
        self.tree_mov.configure(yscrollcommand=scroll.set)
        self.tree_mov.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        for col, head in [("id", "ID"), ("tipo", "Tipo"), ("concepto", "Concepto"), ("monto", "Monto"), ("fecha", "Fecha")]:
            self.tree_mov.heading(col, text=head)
            self.tree_mov.column(col, width=60 if col == "id" else (120 if col == "tipo" else (280 if col == "concepto" else 90)))

        tk.Button(f_tabla, text="Actualizar", command=self._actualizar_estado, bg=self.COL_PANEL, fg=self.COL_TEXT,
                  font=("Segoe UI", 9), relief="flat", cursor="hand2").grid(row=1, column=0, sticky="w", pady=(8, 0))

        # --- REGISTRO DE MOVIMIENTOS (Ingreso + Egreso) ---
        f_mov = tk.LabelFrame(container, text="  Registrar Movimiento  ", bg=self.COL_CARD, font=("Segoe UI", 10, "bold"),
                              fg=self.COL_TEXT, padx=16, pady=12, relief="solid", bd=1)
        f_mov.pack(fill="x", pady=(0, 16))
        f_mov.grid_columnconfigure(3, weight=1)

        # Ingreso: concepto fijo + observación (ej: "depósito de factura...", "abono factura...")
        tk.Label(f_mov, text="Ingreso:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        self.combo_ingreso = ttk.Combobox(f_mov, textvariable=self.var_concepto_ingreso, values=CONCEPTOS_INGRESO, width=18, font=("Segoe UI", 10), state="readonly")
        self.combo_ingreso.grid(row=0, column=1, sticky="w", padx=(0, 8), pady=4)
        tk.Label(f_mov, text="Observación:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).grid(row=0, column=2, sticky="w", padx=(0, 4), pady=4)
        self.ent_observacion_ingreso = tk.Entry(f_mov, textvariable=self.var_observacion_ingreso, width=28, font=("Segoe UI", 10))
        self.ent_observacion_ingreso.grid(row=0, column=3, sticky="ew", padx=(0, 8), pady=4)
        tk.Label(f_mov, text="Monto $:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).grid(row=0, column=4, sticky="w", padx=(0, 4), pady=4)
        tk.Entry(f_mov, textvariable=self.var_monto_ingreso, width=10, font=("Segoe UI", 10)).grid(row=0, column=5, sticky="w", padx=(0, 8), pady=4)
        self.btn_ingreso = tk.Button(f_mov, text="+ Ingreso", command=self._registrar_ingreso,
                                     bg=self.COL_SUCCESS, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=12)
        self.btn_ingreso.grid(row=0, column=6, sticky="w", padx=(0, 0), pady=4)

        # Egreso (conceptos fijos, sin observación)
        tk.Label(f_mov, text="Egreso:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", padx=(0, 8), pady=4)
        self.combo_egreso = ttk.Combobox(f_mov, textvariable=self.var_concepto_egreso, values=CONCEPTOS_EGRESO, width=18, font=("Segoe UI", 10), state="readonly")
        self.combo_egreso.grid(row=1, column=1, sticky="w", padx=(0, 8), pady=4)
        tk.Frame(f_mov, bg=self.COL_CARD, width=1).grid(row=1, column=2, columnspan=2, sticky="w")
        tk.Label(f_mov, text="Monto $:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).grid(row=1, column=4, sticky="w", padx=(0, 4), pady=4)
        tk.Entry(f_mov, textvariable=self.var_monto_egreso, width=10, font=("Segoe UI", 10)).grid(row=1, column=5, sticky="w", padx=(0, 8), pady=4)
        self.btn_egreso = tk.Button(f_mov, text="- Egreso", command=self._registrar_egreso,
                                    bg=self.COL_WARNING, fg="white", font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2", padx=12)
        self.btn_egreso.grid(row=1, column=6, sticky="w", padx=(0, 0), pady=4)


    def _formatear_fecha_hora(self, valor):
        """Convierte timestamp a formato dd/mm/yyyy HH:MM para mostrar fecha y hora de la acción."""
        if valor is None:
            return ""
        if isinstance(valor, datetime):
            return valor.strftime("%d/%m/%Y %H:%M")
        if isinstance(valor, date):
            return valor.strftime("%d/%m/%Y")
        try:
            dt = datetime.fromisoformat(str(valor).replace("Z", "+00:00")[:19])
            return dt.strftime("%d/%m/%Y %H:%M")
        except (ValueError, TypeError):
            return str(valor)[:16] if valor else ""

    def _actualizar_estado(self):
        """Sincroniza la UI con el estado de la caja."""
        fila_hoy = self.modelo_caja.caja_hoy_estado()
        estado_actual = (fila_hoy[7] or "").strip().lower() if fila_hoy else ""
        self.caja_actual = self.modelo_caja.caja_abierta_hoy()

        if self.caja_actual and estado_actual == "abierta":
            id_caja = self.caja_actual[0]
            monto_ini = float(self.caja_actual[3] or 0)
            ingresos = float(self.caja_actual[4] or 0)
            egresos = float(self.caja_actual[5] or 0)
            saldo = monto_ini + ingresos - egresos

            self.lbl_estado.config(text="ABIERTA", fg=self.COL_SUCCESS)
            self.btn_abrir.config(state="disabled")
            self.ent_monto_ini.config(state="disabled")
            self.btn_cerrar.config(state="normal")
            self.btn_egreso.config(state="normal")
            self.btn_ingreso.config(state="normal")

            self.lbl_monto_inicial.config(text=f"Monto inicial: ${monto_ini:.2f}")
            self.lbl_ingresos.config(text=f"Ingresos: ${ingresos:.2f}")
            self.lbl_egresos.config(text=f"Egresos: ${egresos:.2f}")
            self.lbl_caja_actual.config(text=f"Saldo Actual: ${saldo:.2f}")

            for i in self.tree_mov.get_children():
                self.tree_mov.delete(i)
            for m in self.modelo_caja.listar_movimientos(id_caja):
                fecha_str = self._formatear_fecha_hora(m[4]) if m[4] else ""
                self.tree_mov.insert("", "end", values=(m[0], m[1], m[2], f"${float(m[3]):.2f}", fecha_str))
        else:
            self.lbl_estado.config(text="CERRADA", fg=self.COL_MUTED)
            self.btn_abrir.config(state="normal")
            self.ent_monto_ini.config(state="normal")
            self.btn_cerrar.config(state="disabled")
            self.btn_egreso.config(state="disabled")
            self.btn_ingreso.config(state="disabled")
            self.lbl_monto_inicial.config(text="Monto inicial: $0.00")
            self.lbl_ingresos.config(text="Ingresos: $0.00")
            self.lbl_egresos.config(text="Egresos: $0.00")
            self.lbl_caja_actual.config(text="Saldo Actual: $0.00")
            for i in self.tree_mov.get_children():
                self.tree_mov.delete(i)

    def _abrir_caja(self):
        txt = self.var_monto_inicial.get().strip()
        if not txt:
            messagebox.showwarning("Apertura", "Ingrese el monto inicial.", parent=self.winfo_toplevel())
            return
        try:
            monto = float(txt)
            if monto < 0:
                messagebox.showerror("Error", "El monto inicial no puede ser negativo.", parent=self.winfo_toplevel())
                return
            ok, res = self.modelo_caja.abrir_caja(id_usuario=self.id_usuario, caja_inicial=monto)
            if ok:
                messagebox.showinfo("Éxito", "Caja abierta correctamente.", parent=self.winfo_toplevel())
                self._actualizar_estado()
            else:
                messagebox.showerror("Error", str(res), parent=self.winfo_toplevel())
        except ValueError:
            messagebox.showerror("Error", "El monto inicial debe ser un número válido.", parent=self.winfo_toplevel())

    def _registrar_ingreso(self):
        """Registra un ingreso con concepto fijo, observación (ej: depósito de factura...) y monto."""
        if not self.caja_actual:
            messagebox.showwarning("Caja", "Debe abrir la caja primero.", parent=self.winfo_toplevel())
            return
        concepto = self.var_concepto_ingreso.get().strip()
        if not concepto:
            messagebox.showwarning("Ingreso", "Seleccione el concepto del ingreso.", parent=self.winfo_toplevel())
            return
        observacion = self.var_observacion_ingreso.get().strip()
        if concepto == "Abono manual" and not observacion:
            messagebox.showwarning("Ingreso", "Para 'Abono manual' indique la factura (ej: Factura FAC-2026-0001).", parent=self.winfo_toplevel())
            return
        concepto_guardar = f"{concepto} - {observacion}" if observacion else concepto
        txt_monto = self.var_monto_ingreso.get().strip()
        if not txt_monto:
            messagebox.showwarning("Ingreso", "Ingrese el monto.", parent=self.winfo_toplevel())
            return
        try:
            monto = float(txt_monto)
            if monto <= 0:
                messagebox.showerror("Ingreso", "El monto debe ser mayor a cero.", parent=self.winfo_toplevel())
                return
            ok, res = self.modelo_caja.registrar_movimiento(
                id_caja=self.caja_actual[0], tipo="INGRESO", concepto=concepto_guardar,
                monto=monto, id_usuario=self.id_usuario
            )
            if ok:
                self.var_monto_ingreso.set("")
                self.var_concepto_ingreso.set("")
                self.var_observacion_ingreso.set("")
                self._actualizar_estado()
                messagebox.showinfo("Éxito", "Ingreso registrado correctamente.", parent=self.winfo_toplevel())
            else:
                messagebox.showerror("Error", str(res), parent=self.winfo_toplevel())
        except ValueError:
            messagebox.showerror("Ingreso", "El monto debe ser un número válido.", parent=self.winfo_toplevel())

    def _registrar_egreso(self):
        if not self.caja_actual:
            messagebox.showwarning("Caja", "Debe abrir la caja primero.", parent=self.winfo_toplevel())
            return
        concepto = self.var_concepto_egreso.get().strip()
        if not concepto:
            messagebox.showwarning("Egreso", "Seleccione el concepto del gasto.", parent=self.winfo_toplevel())
            return
        txt_monto = self.var_monto_egreso.get().strip()
        if not txt_monto:
            messagebox.showwarning("Egreso", "Ingrese el monto del gasto.", parent=self.winfo_toplevel())
            return
        try:
            monto = float(txt_monto)
            if monto <= 0:
                messagebox.showerror("Egreso", "El monto debe ser mayor a cero.", parent=self.winfo_toplevel())
                return
            ok, res = self.modelo_caja.registrar_movimiento(
                id_caja=self.caja_actual[0], tipo="EGRESO", concepto=concepto,
                monto=monto, id_usuario=self.id_usuario
            )
            if ok:
                self.var_monto_egreso.set("")
                self.var_concepto_egreso.set("")
                self._actualizar_estado()
                messagebox.showinfo("Éxito", "Egreso registrado correctamente.", parent=self.winfo_toplevel())
            else:
                messagebox.showerror("Error", str(res), parent=self.winfo_toplevel())
        except ValueError:
            messagebox.showerror("Egreso", "El monto debe ser un número válido.", parent=self.winfo_toplevel())

    def _cerrar_caja(self):
        if not self.caja_actual:
            messagebox.showwarning("Caja", "No hay caja abierta para cerrar.", parent=self.winfo_toplevel())
            return
        monto_ini = float(self.caja_actual[3] or 0)
        ingresos = float(self.caja_actual[4] or 0)
        egresos = float(self.caja_actual[5] or 0)
        saldo_f = monto_ini + ingresos - egresos
        resumen = f"Monto inicial: ${monto_ini:.2f}\nIngresos: ${ingresos:.2f}\nEgresos: ${egresos:.2f}\n\nSaldo final: ${saldo_f:.2f}"
        if not messagebox.askyesno("Confirmar cierre", f"¿Cerrar la caja?\n\n{resumen}\n\nNo podrá registrar más movimientos hoy.", parent=self.winfo_toplevel()):
            return
        id_caja = self.caja_actual[0]
        ok, res = self.modelo_caja.cerrar_caja(id_caja)
        if ok:
            messagebox.showinfo("Éxito", f"Caja cerrada correctamente.\nSaldo final: ${res:.2f}", parent=self.winfo_toplevel())
            self.caja_actual = None
            self._actualizar_estado()
        else:
            messagebox.showerror("Error", str(res), parent=self.winfo_toplevel())

    def _mostrar_historial(self):
        """Ventana con historial de cajas recientes."""
        registros = self.modelo_caja.listar_cajas_recientes(7)
        win = tk.Toplevel(self)
        win.title("Historial de Caja")
        win.geometry("620x400")
        win.transient(self.winfo_toplevel())
        win.configure(bg=self.COL_CARD)
        f = tk.Frame(win, bg=self.COL_CARD, padx=20, pady=20)
        f.pack(fill="both", expand=True)
        tk.Label(f, text="Cajas de los últimos 7 días", font=("Segoe UI", 12, "bold"), bg=self.COL_CARD).pack(anchor="w", pady=(0, 10))
        cols = ("fecha", "inicial", "ingresos", "egresos", "final", "estado")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=12)
        scroll = ttk.Scrollbar(f, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        for c, h in [("fecha", "Fecha"), ("inicial", "Inicial"), ("ingresos", "Ingresos"), ("egresos", "Egresos"), ("final", "Final"), ("estado", "Estado")]:
            tree.heading(c, text=h)
            tree.column(c, width=100 if c == "fecha" else 90)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        for r in registros:
            fecha, ini, ing, eg, fin, est = r[0], float(r[1] or 0), float(r[2] or 0), float(r[3] or 0), r[4], r[5] or ""
            tree.insert("", "end", values=(str(fecha), f"${ini:.2f}", f"${ing:.2f}", f"${eg:.2f}", f"${float(fin or 0):.2f}" if fin else "-", est))
        tk.Button(f, text="Cerrar", command=win.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", cursor="hand2").pack(pady=(12, 0))
