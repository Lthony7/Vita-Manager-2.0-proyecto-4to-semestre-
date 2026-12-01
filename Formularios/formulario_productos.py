import tkinter as tk
from tkinter import ttk, messagebox
import Util.generico as utl
from Util.paleta import PALETA_TRACEFLOW
from Modulo.Productos import Productos

try:
    from PIL import Image, ImageTk

    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class ProductosView(tk.Frame):  # ✅ Cambiado a tk.Frame para soportar fondo

    def __init__(self, parent, rol_actual=None, palette=None):
        super().__init__(parent)
        self.rol_actual = (rol_actual or "").strip().lower()
        self.pack(fill="both", expand=True)

        # ✅ Paleta centralizada
        palette = palette or PALETA_TRACEFLOW
        self.COL_BG = palette.get("COL_BG", PALETA_TRACEFLOW["COL_BG"])
        self.COL_PANEL = palette.get("COL_PANEL", PALETA_TRACEFLOW["COL_PANEL"])
        self.COL_CARD = palette.get("COL_CARD", PALETA_TRACEFLOW["COL_CARD"])
        self.COL_TEXT = palette.get("COL_TEXT", PALETA_TRACEFLOW["COL_TEXT"])
        self.COL_MUTED = palette.get("COL_MUTED", PALETA_TRACEFLOW["COL_MUTED"])
        self.COL_ACCENT = palette.get("COL_ACCENT", PALETA_TRACEFLOW["COL_ACCENT"])
        self.COL_BTN = palette.get("COL_BTN", PALETA_TRACEFLOW.get("COL_BTN", "#6366f1"))

        self.configure(bg=self.COL_BG)

        # Estado y Conexión (solo consulta; la gestión es en Inventario)
        self.productos = Productos()
        self.var_buscar = tk.StringVar()
        self._datos_actuales = []  # para ordenar por columnas
        self._sort_col = None
        self._sort_asc = True
        self._build_ui()
        # La tabla inicia vacía: el vendedor usa "Mostrar todo" o "Actualizar" cuando lo necesite.

    def _build_ui(self):
        root = tk.Frame(self, bg=self.COL_BG)
        root.pack(fill="both", expand=True)
        root.grid_rowconfigure(1, weight=1)
        root.grid_columnconfigure(0, weight=1)

        # --- Header ---
        header = tk.Frame(root, bg=self.COL_PANEL, padx=16, pady=12)
        header.grid(row=0, column=0, sticky="ew")

        tk.Label(header, text="Consulta de Productos", bg=self.COL_PANEL,
                 fg=self.COL_TEXT, font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(header, text="Vista de lo disponible. Filtrar por ID (solo ese producto) o por nombre (ej.: Leche muestra todos los productos que contengan «Leche»).",
                 bg=self.COL_PANEL, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w")

        # --- Cuerpo: buscador + tabla ---
        body = tk.Frame(root, bg=self.COL_BG)
        body.grid(row=1, column=0, sticky="nsew", padx=20, pady=20)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat",
                     "font": ("Segoe UI", 10, "bold"), "cursor": "hand2"}
        right_panel = tk.Frame(body, bg=self.COL_CARD)
        right_panel.grid(row=0, column=0, sticky="nsew")
        right_panel.grid_rowconfigure(1, weight=1)
        right_panel.grid_columnconfigure(0, weight=1)

        # Buscador superior
        search_frame = tk.Frame(right_panel, bg=self.COL_CARD, padx=15, pady=10)
        search_frame.grid(row=0, column=0, sticky="ew", pady=15)

        tk.Label(search_frame, text="🔍", bg=self.COL_CARD).pack(side="left", padx=5)
        tk.Entry(search_frame, textvariable=self.var_buscar, font=("Segoe UI", 11)).pack(side="left", fill="x",
                                                                                         expand=True, padx=5)
        tk.Button(search_frame, text="Filtrar", command=self._filter, **btn_style, padx=15).pack(side="left", padx=5)
        tk.Button(search_frame, text="Mostrar todo", command=self._mostrar_todo, **btn_style, padx=10).pack(side="left", padx=5)
        tk.Button(search_frame, text="Actualizar", command=self._actualizar_stock, **btn_style, padx=10).pack(side="left")

        # Tabla de Productos
        table_frame = tk.Frame(right_panel, bg=self.COL_CARD)
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        cols = ("id_productos", "marca", "stock", "precio")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings")
        self.tree.grid(row=0, column=0, sticky="nsew")

        self._heading_texts = {"id_productos": "Id", "marca": "Producto", "stock": "Stock", "precio": "Precio"}
        self.tree.heading("id_productos", text="Id", command=lambda: self._sort_by("id_productos"))
        self.tree.heading("marca", text="Producto", command=lambda: self._sort_by("marca"))
        self.tree.heading("stock", text="Stock", command=lambda: self._sort_by("stock"))
        self.tree.heading("precio", text="Precio", command=lambda: self._sort_by("precio"))
        self.tree.column("id_productos", width=50, anchor="center", minwidth=40)
        self.tree.column("marca", width=380, anchor="w", minwidth=120)
        self.tree.column("stock", width=50, anchor="center", minwidth=40)
        self.tree.column("precio", width=60, anchor="center", minwidth=50)

        # Botón Ver detalles debajo de la tabla
        btn_frame = tk.Frame(right_panel, bg=self.COL_CARD, pady=10)
        btn_frame.grid(row=2, column=0, sticky="w")
        tk.Button(btn_frame, text="Ver detalles", command=self._ver_detalles_producto, **btn_style, padx=12).pack(side="left")

    # ---------------- Lógica de Datos (solo consulta) ----------------

    def _mostrar_todo(self):
        """Carga y muestra todos los productos (para cuando el vendedor necesita ver el catálogo)."""
        try:
            rows = self.productos.listar()
            self._fill_table(rows)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar la lista: {e}")

    def _actualizar_stock(self):
        """Refresca el stock actual desde la base de datos, manteniendo el filtro activo."""
        try:
            rows = self.productos.listar()
            q = self.var_buscar.get().strip()
            if q:
                if q.isdigit():
                    id_buscado = int(q)
                    rows = [p for p in rows if (p[0] == id_buscado) or (int(p[0]) == id_buscado)]
                else:
                    q_lower = q.lower()
                    rows = [p for p in rows if q_lower in str(p[1]).lower()]
            self._fill_table(rows)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo actualizar: {e}")

    def _fill_table(self, rows):
        self._datos_actuales = list(rows)
        self.tree.delete(*self.tree.get_children())
        for p in rows:
            self.tree.insert("", "end", values=(p[0], p[1], p[2], f"{p[3]:.2f}"))
        self._actualizar_indicador_orden()

    def _sort_by(self, col_key):
        """Ordena por la columna clicada; mismo clic alterna ascendente/descendente."""
        idx = {"id_productos": 0, "marca": 1, "stock": 2, "precio": 3}.get(col_key, 0)
        if self._sort_col == col_key:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col_key
            self._sort_asc = True
        numeric = idx in (0, 2, 3)
        key = (lambda p: (p[idx] if numeric else str(p[idx]).lower())) if idx != 3 else (lambda p: float(p[idx]))
        self._datos_actuales.sort(key=key, reverse=not self._sort_asc)
        self.tree.delete(*self.tree.get_children())
        for p in self._datos_actuales:
            self.tree.insert("", "end", values=(p[0], p[1], p[2], f"{p[3]:.2f}"))
        self._actualizar_indicador_orden()

    def _actualizar_indicador_orden(self):
        for col, nombre in self._heading_texts.items():
            suf = " ▲" if self._sort_col == col and self._sort_asc else (" ▼" if self._sort_col == col else "")
            self.tree.heading(col, text=nombre + suf, command=lambda c=col: self._sort_by(c))

    def _filter(self):
        """Filtra por ID (exacto) si se ingresa solo número; por nombre (contiene) si se ingresa texto."""
        q = self.var_buscar.get().strip()
        if not q:
            self._mostrar_todo()
            return
        try:
            todos = self.productos.listar()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar la lista: {e}")
            return
        if q.isdigit():
            # Solo números → búsqueda por ID: mostrar únicamente el producto con ese ID
            id_buscado = int(q)
            rows = [p for p in todos if (p[0] == id_buscado) or (int(p[0]) == id_buscado)]
        else:
            # Texto → búsqueda por nombre: todos los productos cuyo nombre contenga el texto
            q_lower = q.lower()
            rows = [p for p in todos if q_lower in str(p[1]).lower()]
        self._fill_table(rows)

    def _obtener_seleccion(self):
        """Devuelve (id, marca, stock, precio) del producto seleccionado o None."""
        sel = self.tree.selection()
        if not sel:
            return None
        item = self.tree.item(sel[0], "values")
        if len(item) < 4:
            return None
        try:
            return int(item[0]), item[1], int(item[2]), float(str(item[3]).replace(",", "."))
        except (ValueError, TypeError):
            return None

    def _ver_detalles_producto(self):
        """Abre ventana con los detalles del producto seleccionado."""
        datos = self._obtener_seleccion()
        if not datos:
            messagebox.showwarning("Productos", "Seleccione un producto de la lista para ver sus detalles.")
            return
        id_prod = datos[0]
        try:
            detalle = self.productos.obtener_por_id(id_prod)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar el producto:\n{e}")
            return
        if not detalle:
            messagebox.showerror("Error", "No se pudo cargar los detalles del producto.")
            return
        id_p, marca, stock, precio = detalle[:4]
        fecha_ingreso = detalle[4] if len(detalle) > 4 else None
        proveedor = detalle[5] if len(detalle) > 5 else None
        unidad_medida = detalle[6] if len(detalle) > 6 else "Unidad"

        win = tk.Toplevel(self)
        win.title(f"Detalles — {marca}")
        win.geometry("420x380")
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg=self.COL_CARD)
        f = tk.Frame(win, bg=self.COL_CARD, padx=24, pady=20)
        f.pack(fill="both", expand=True)

        tk.Label(f, text="Detalles del producto", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=14)

        def _fila(lbl, valor):
            r = tk.Frame(f, bg=self.COL_CARD)
            r.pack(fill="x", pady=8)
            tk.Label(r, text=lbl + ":", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10), width=22, anchor="w").pack(side="left")
            tk.Label(r, text=str(valor or "—"), bg=self.COL_CARD, fg=self.COL_TEXT, font=("Segoe UI", 11)).pack(side="left", padx=8)

        if fecha_ingreso:
            if hasattr(fecha_ingreso, "strftime"):
                fecha_txt = fecha_ingreso.strftime("%d/%m/%Y")
            elif hasattr(fecha_ingreso, "date"):
                fecha_txt = fecha_ingreso.date().strftime("%d/%m/%Y")
            else:
                fecha_txt = str(fecha_ingreso)[:10]
        else:
            fecha_txt = "—"

        _fila("ID", id_p)
        _fila("Nombre / Marca", marca)
        _fila("Stock actual", stock)
        _fila("Precio", f"{float(precio or 0):.2f}")
        _fila("Proveedor", proveedor)
        _fila("Unidad de medida", unidad_medida)
        _fila("Fecha de ingreso", fecha_txt)

        tk.Button(f, text="Cerrar", command=win.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT,
                 relief="flat", font=("Segoe UI", 10), cursor="hand2").pack(fill="x", pady=16)