import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, timedelta
from Util.Exportaciones import exportar_a_pdf, exportar_a_excel
from Util.paleta import PALETA_TRACEFLOW
from Modulo.Clientes import Clientes
from Modulo.Reportes import Reportes


class ClientesView(tk.Frame):
    def __init__(self, parent, rol_actual=None, palette=None):
        super().__init__(parent)
        self.pack(fill="both", expand=True)
        self.rol_actual = rol_actual

        # Configuración de Paleta
        p = palette or PALETA_TRACEFLOW
        self.COL_BG = p.get("COL_BG", "#f3f4f6")
        self.COL_PANEL = p.get("COL_PANEL", "#ffffff")
        self.COL_CARD = p.get("COL_CARD", "#ffffff")
        self.COL_TEXT = p.get("COL_TEXT", "#1f2937")
        self.COL_MUTED = p.get("COL_MUTED", "#6b7280")
        self.COL_ACCENT = p.get("COL_ACCENT", "#4f46e5")
        self.COL_BTN = p.get("COL_BTN", "#6366f1")

        self.configure(bg=self.COL_BG)

        # Modelo y Estado
        self.modelo = Clientes()
        self._datos_actuales = []
        self._sort_col = None
        self._sort_asc = True

        # Variables Corregidas
        self.var_id = tk.StringVar()  # Antes var_id_cliente en algunos métodos
        self.var_cedula = tk.StringVar()
        self.var_nombres = tk.StringVar()
        self.var_apellidos = tk.StringVar()
        self.var_telefono = tk.StringVar()
        self.var_direccion = tk.StringVar()
        self.var_buscar = tk.StringVar()

        self._build_ui()

    def _build_ui(self):
        # Contenedor Principal
        root = tk.Frame(self, bg=self.COL_BG)
        root.pack(fill="both", expand=True)

        # --- HEADER ---
        header = tk.Frame(root, bg=self.COL_PANEL, padx=20, pady=15)
        header.pack(fill="x")
        tk.Label(header, text="Gestión de Clientes", bg=self.COL_PANEL, fg=self.COL_TEXT,
                 font=("Segoe UI", 16, "bold")).pack(side="left")

        # --- CUERPO ---
        body = tk.Frame(root, bg=self.COL_BG)
        body.pack(fill="both", expand=True, padx=20, pady=20)

        # PANEL IZQUIERDO: Formulario
        form_frame = tk.Frame(body, bg=self.COL_BG, width=280)
        form_frame.pack(side="left", fill="y", padx=(0, 20))
        form_frame.pack_propagate(False)

        form_container = tk.LabelFrame(form_frame, text=" Datos del Cliente ",
                                       bg="white", padx=15, pady=15, font=("Segoe UI", 10, "bold"))
        form_container.pack(fill="both", expand=True)

        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat", "font": ("Segoe UI", 10, "bold"),
                     "cursor": "hand2"}

        tk.Button(form_container, text="+ NUEVO CLIENTE", command=self._abrir_formulario_nuevo_cliente, **btn_style,
                  pady=8).pack(fill="x", pady=(0, 10))

        # Campos
        self._crear_campo(form_container, "ID Cliente:", self.var_id, state="readonly")
        self.entry_cedula = self._crear_campo(form_container, "Cédula/RUC:", self.var_cedula)
        self._crear_campo(form_container, "Nombres:", self.var_nombres)
        self._crear_campo(form_container, "Apellidos:", self.var_apellidos)
        self._crear_campo(form_container, "Teléfono:", self.var_telefono)
        self._crear_campo(form_container, "Dirección:", self.var_direccion)

        # Botones de Acción
        tk.Button(form_container, text="ACTUALIZAR", command=self.actualizar, **btn_style, pady=8).pack(fill="x",
                                                                                                        pady=(15, 5))

        if str(self.rol_actual).lower() == "administrador":
            tk.Button(form_container, text="ELIMINAR", command=self._quitar_del_listado,
                      bg="#ef4444", fg="white", relief="flat", font=("Segoe UI", 9, "bold")).pack(fill="x", pady=2)

        tk.Button(form_container, text="VER COMPRAS", command=self._ver_compras_por_periodo,
                  bg=self.COL_PANEL, fg=self.COL_TEXT, relief="ridge", font=("Segoe UI", 9)).pack(fill="x",
                                                                                                  pady=(10, 2))

        tk.Button(form_container, text="LIMPIAR", command=self.limpiar,
                  bg="#e5e7eb", fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 9)).pack(fill="x", pady=2)

        # PANEL DERECHO: Tabla
        right_panel = tk.Frame(body, bg=self.COL_BG)
        right_panel.pack(side="right", fill="both", expand=True)

        # Buscador
        search_frame = tk.Frame(right_panel, bg="white", padx=15, pady=10)
        search_frame.pack(fill="x", pady=(0, 15))

        tk.Label(search_frame, text="Buscar (ID o cédula):", bg="white", font=("Segoe UI", 10)).pack(side="left")
        tk.Entry(search_frame, textvariable=self.var_buscar, font=("Segoe UI", 11)).pack(side="left", fill="x",
                                                                                         expand=True, padx=10)
        tk.Button(search_frame, text="🔍 Filtrar", command=self.filtrar_clientes, **btn_style, padx=15).pack(side="left",
                                                                                                            padx=5)
        tk.Button(search_frame, text="Mostrar Todo", command=self.cargar_todos, bg="#9ca3af", fg="white", relief="flat",
                  padx=10).pack(side="left")

        # Tabla
        table_frame = tk.Frame(right_panel, bg="white")
        table_frame.pack(fill="both", expand=True)

        cols = ("id", "cedula", "nombres", "apellidos", "telefono", "direccion")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")

        self._heading_texts = {"id": "ID", "cedula": "Cédula", "nombres": "Nombres", "apellidos": "Apellidos",
                               "telefono": "Tlf", "direccion": "Dirección"}
        for c, t in self._heading_texts.items():
            self.tree.heading(c, text=t, command=lambda _c=c: self._sort_by(_c))
            self.tree.column(c, width=100)

        self.tree.column("id", width=40, anchor="center")
        self.tree.column("direccion", width=200)

        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self.seleccionar)

    def _crear_campo(self, parent, label_text, variable, state="normal"):
        tk.Label(parent, text=label_text, bg="white", fg=self.COL_MUTED, font=("Segoe UI", 8)).pack(anchor="w",
                                                                                                    pady=(5, 0))
        entry = tk.Entry(parent, textvariable=variable, state=state, font=("Segoe UI", 10))
        entry.pack(fill="x", pady=(2, 5))
        return entry

    def limpiar(self):
        for v in [self.var_id, self.var_cedula, self.var_nombres, self.var_apellidos, self.var_telefono,
                  self.var_direccion, self.var_buscar]:
            v.set("")

    def cargar_todos(self):
        rows = self.modelo.listar()
        self._llenar_tabla(rows)

    def filtrar_clientes(self):
        val = self.var_buscar.get().strip()
        rows = self.modelo.buscar(val) if val else self.modelo.listar()
        self._llenar_tabla(rows)

    def _llenar_tabla(self, rows):
        self._datos_actuales = list(rows)
        self.tree.delete(*self.tree.get_children())
        for r in rows:
            self.tree.insert("", "end", values=r)

    def seleccionar(self, event):
        item = self.tree.focus()
        if item:
            val = self.tree.item(item, "values")
            self.var_id.set(val[0]);
            self.var_cedula.set(val[1])
            self.var_nombres.set(val[2]);
            self.var_apellidos.set(val[3])
            self.var_telefono.set(val[4]);
            self.var_direccion.set(val[5])

    def actualizar(self):
        if not self.var_id.get():
            messagebox.showwarning("Aviso", "Seleccione un cliente de la lista para actualizar.")
            return

        id_cliente = self.var_id.get()
        res = self.modelo.actualizar(
            int(id_cliente), self.var_cedula.get(),
            self.var_nombres.get(), self.var_apellidos.get(),
            self.var_telefono.get(), self.var_direccion.get()
        )
        if res:
            messagebox.showinfo("Éxito", "Cliente actualizado correctamente.", parent=self.winfo_toplevel())
            self.var_buscar.set(id_cliente)
            self.filtrar_clientes()
        else:
            messagebox.showerror("Error", "No se pudo actualizar el cliente.", parent=self.winfo_toplevel())

    def _quitar_del_listado(self):
        if not self.var_id.get():
            messagebox.showwarning("Aviso", "Seleccione un cliente de la lista para eliminar.", parent=self.winfo_toplevel())
            return
        nombre = f"{self.var_nombres.get()} {self.var_apellidos.get()}".strip() or self.var_cedula.get() or f"ID {self.var_id.get()}"
        if not messagebox.askyesno("Confirmar eliminación", f"¿Eliminar definitivamente al cliente \"{nombre}\"? Esta acción no se puede deshacer.", parent=self.winfo_toplevel()):
            return
        if self.modelo.eliminar(int(self.var_id.get())):
            messagebox.showinfo("Éxito", "Cliente eliminado correctamente.", parent=self.winfo_toplevel())
            self.cargar_todos()
            self.limpiar()
        else:
            messagebox.showerror("Error", "No se pudo eliminar el cliente (puede tener facturas o abonos asociados).", parent=self.winfo_toplevel())

    def _abrir_formulario_nuevo_cliente(self):
        """Ventana emergente para registrar cliente rápido."""
        win = tk.Toplevel(self)
        win.title("Nuevo Cliente")
        win.geometry("350x450")
        win.configure(bg="white")
        win.grab_set()

        cont = tk.Frame(win, bg="white", padx=20, pady=20)
        cont.pack(fill="both")

        v_ced = tk.StringVar();
        v_nom = tk.StringVar();
        v_ape = tk.StringVar()
        v_tlf = tk.StringVar();
        v_dir = tk.StringVar()

        tk.Label(cont, text="Registro Rápido", font=("Segoe UI", 12, "bold"), bg="white").pack(pady=10)
        self._crear_campo(cont, "Cédula/RUC:", v_ced)
        self._crear_campo(cont, "Nombres:", v_nom)
        self._crear_campo(cont, "Apellidos:", v_ape)
        self._crear_campo(cont, "Teléfono:", v_tlf)
        self._crear_campo(cont, "Dirección:", v_dir)

        def guardar():
            if not v_ced.get().strip() or not v_nom.get().strip():
                messagebox.showwarning("Datos requeridos", "Cédula y Nombres son obligatorios.", parent=win)
                return
            if self.modelo.guardar(v_ced.get(), v_nom.get(), v_ape.get(), v_tlf.get(), v_dir.get()):
                messagebox.showinfo("Éxito", "Cliente registrado correctamente.", parent=win)
                win.destroy()
                self.cargar_todos()
            else:
                messagebox.showerror("Error", "No se pudo guardar el cliente (verifique que la cédula no esté duplicada).", parent=win)

        tk.Button(cont, text="GUARDAR CLIENTE", command=guardar,
                  **{"bg": self.COL_ACCENT, "fg": "white", "relief": "flat", "pady": 8}).pack(fill="x", pady=20)

    def _ver_compras_por_periodo(self):
        """Abre ventana con historial de compras/facturas del cliente seleccionado."""
        if not self.var_id.get():
            messagebox.showwarning("Aviso", "Seleccione un cliente de la lista para ver sus compras.", parent=self.winfo_toplevel())
            return

        id_cliente = int(self.var_id.get())
        nombre = f"{self.var_nombres.get()} {self.var_apellidos.get()}".strip() or self.var_cedula.get() or f"ID {id_cliente}"

        # Ventana con opción de rango de fechas
        win = tk.Toplevel(self)
        win.title("Compras del cliente")
        win.geometry("650x480")
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg="white")

        f = tk.Frame(win, bg="white", padx=20, pady=15)
        f.pack(fill="both", expand=True)

        tk.Label(f, text=f"Historial de compras — {nombre}", bg="white", fg=self.COL_TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 10))

        # Rango de fechas (opcional)
        rango_frame = tk.Frame(f, bg="white")
        rango_frame.pack(fill="x", pady=(0, 10))
        tk.Label(rango_frame, text="Desde:", bg="white", font=("Segoe UI", 9)).pack(side="left", padx=(0, 5))
        var_desde = tk.StringVar(value=(date.today() - timedelta(days=365)).strftime("%Y-%m-%d"))
        tk.Entry(rango_frame, textvariable=var_desde, font=("Segoe UI", 10), width=12).pack(side="left", padx=(0, 15))
        tk.Label(rango_frame, text="Hasta:", bg="white", font=("Segoe UI", 9)).pack(side="left", padx=(0, 5))
        var_hasta = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        tk.Entry(rango_frame, textvariable=var_hasta, font=("Segoe UI", 10), width=12).pack(side="left", padx=(0, 15))

        reportes = Reportes()

        def aplicar_filtro():
            try:
                d = var_desde.get().strip()
                h = var_hasta.get().strip()
                desde = date.fromisoformat(d) if d else None
                hasta = date.fromisoformat(h) if h else None
            except ValueError:
                desde, hasta = None, None
            filas = reportes.facturas_por_cliente(id_cliente, desde, hasta)
            for i in tree.get_children():
                tree.delete(i)
            for r in filas:
                cod, fec, tot, est = r
                fec_txt = fec.strftime("%d/%m/%Y") if hasattr(fec, "strftime") else str(fec)[:10]
                tree.insert("", "end", values=(cod, fec_txt, f"${float(tot):.2f}", est))

        tk.Button(rango_frame, text="Aplicar", command=aplicar_filtro, bg=self.COL_BTN, fg="white",
                  relief="flat", font=("Segoe UI", 9), cursor="hand2").pack(side="left", padx=5)

        tree_frame = tk.Frame(f, bg="white")
        tree_frame.pack(fill="both", expand=True)
        cols = ("Codigo", "Fecha", "Total", "Estado")
        tree = ttk.Treeview(tree_frame, columns=cols, show="headings", height=12)
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=120)
        tree.column("Codigo", width=100)
        tree.column("Total", width=90)
        scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        aplicar_filtro()  # Cargar datos al abrir

        tk.Button(f, text="Cerrar", command=win.destroy, bg="#9ca3af", fg="white",
                  relief="flat", font=("Segoe UI", 10), cursor="hand2").pack(pady=(10, 0))

    def _sort_by(self, col):
        """Lógica de ordenamiento de tabla."""
        self._sort_asc = not self._sort_asc
        self._datos_actuales.sort(key=lambda x: str(x[list(self._heading_texts.keys()).index(col)]),
                                  reverse=not self._sort_asc)
        self._llenar_tabla(self._datos_actuales)