# Módulo Inventario: registro de ingreso de productos (bodega)
import tkinter as tk
from tkinter import ttk, messagebox
from Util.paleta import PALETA_TRACEFLOW
from Modulo.Productos import Productos
from Util.config_app import get_umbral_stock_bajo, set_umbral_stock_bajo

UNIDADES_MEDIDA = ("Unidad", "Caja", "Kg", "Litro", "Gramo", "ml", "Paquete", "Docena")


class InventarioView(tk.Frame):
    def __init__(self, parent, rol_actual=None, palette=None):
        super().__init__(parent)
        self.pack(fill="both", expand=True)
        self.rol_actual = rol_actual or ""
        self.modelo = Productos()

        palette = palette or PALETA_TRACEFLOW
        self.COL_BG = palette.get("COL_BG", PALETA_TRACEFLOW["COL_BG"])
        self.COL_PANEL = palette.get("COL_PANEL", PALETA_TRACEFLOW["COL_PANEL"])
        self.COL_CARD = palette.get("COL_CARD", PALETA_TRACEFLOW["COL_CARD"])
        self.COL_TEXT = palette.get("COL_TEXT", PALETA_TRACEFLOW["COL_TEXT"])
        self.COL_MUTED = palette.get("COL_MUTED", PALETA_TRACEFLOW["COL_MUTED"])
        self.COL_BTN = palette.get("COL_BTN", PALETA_TRACEFLOW.get("COL_BTN", "#6366f1"))

        self.configure(bg=self.COL_BG)
        self.var_cantidad = tk.StringVar(value="")
        self.var_umbral = tk.StringVar(value=str(get_umbral_stock_bajo() or 10))
        self._datos_actuales = []
        self._sort_col = None
        self._sort_asc = True
        self._build_ui()
        self._cargar_tabla()

    def _build_ui(self):
        root = tk.Frame(self, bg=self.COL_BG)
        root.pack(fill="both", expand=True)
        root.grid_rowconfigure(1, weight=1)
        root.grid_columnconfigure(0, weight=1)

        header = tk.Frame(root, bg=self.COL_PANEL, padx=20, pady=15)
        header.grid(row=0, column=0, sticky="ew")
        tk.Label(header, text="Módulo: Inventario — Ingreso de productos", bg=self.COL_PANEL, fg=self.COL_TEXT,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(header, text="Registre aquí el producto que ingresa al sistema. Seleccione un producto y la cantidad a sumar, o agregue un producto nuevo.",
                 bg=self.COL_PANEL, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")

        body = tk.Frame(root, bg=self.COL_BG)
        body.grid(row=1, column=0, sticky="nsew", padx=20, pady=20)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        card = tk.Frame(body, bg=self.COL_CARD, padx=16, pady=16)
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_rowconfigure(1, weight=1)
        card.grid_rowconfigure(2, weight=0)
        card.grid_columnconfigure(0, weight=1)
        tk.Label(card, text="Productos en el sistema", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 11, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 8))
        frame_tabla = tk.Frame(card, bg=self.COL_CARD)
        frame_tabla.grid(row=1, column=0, sticky="nsew")
        frame_tabla.grid_rowconfigure(0, weight=1)
        frame_tabla.grid_columnconfigure(0, weight=1)
        frame_tabla.grid_rowconfigure(0, weight=1)
        frame_tabla.grid_columnconfigure(0, weight=1)
        cols = ("id", "marca", "stock", "precio")
        self.tree = ttk.Treeview(frame_tabla, columns=cols, show="headings", height=12)
        scroll = ttk.Scrollbar(frame_tabla, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self._heading_texts = {"id": "Id", "marca": "Producto", "stock": "Stock", "precio": "Precio"}
        self.tree.heading("id", text="Id", command=lambda: self._sort_by("id"))
        self.tree.heading("marca", text="Producto", command=lambda: self._sort_by("marca"))
        self.tree.heading("stock", text="Stock", command=lambda: self._sort_by("stock"))
        self.tree.heading("precio", text="Precio", command=lambda: self._sort_by("precio"))
        self.tree.column("id", width=50)      # máx 3 dígitos
        self.tree.column("marca", width=380)  # ancho para descripción
        self.tree.column("stock", width=50)   # pequeño como Id
        self.tree.column("precio", width=60)   # pequeño como Id

        row_ingreso = tk.Frame(card, bg=self.COL_CARD)
        row_ingreso.grid(row=2, column=0, sticky="w", pady=(12, 8))
        tk.Label(row_ingreso, text="Cantidad a ingresar:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(side="left", padx=(0, 8))
        tk.Entry(row_ingreso, textvariable=self.var_cantidad, font=("Segoe UI", 11), width=10).pack(side="left", padx=(0, 12))
        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat", "font": ("Segoe UI", 10, "bold"), "cursor": "hand2"}
        tk.Button(row_ingreso, text="Registrar ingreso (sumar al stock)", command=self._registrar_ingreso, **btn_style).pack(side="left", padx=(0, 12))
        tk.Button(row_ingreso, text="Actualizar tabla", command=self._cargar_tabla, bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 10), cursor="hand2").pack(side="left", padx=(0, 20))
        tk.Label(row_ingreso, text="Umbral alerta:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(0, 4))
        tk.Entry(row_ingreso, textvariable=self.var_umbral, font=("Segoe UI", 10), width=5).pack(side="left", padx=(0, 4))
        tk.Button(row_ingreso, text="Guardar", command=self._guardar_umbral, bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 9), cursor="hand2").pack(side="left")
        row_acciones = tk.Frame(card, bg=self.COL_CARD)
        row_acciones.grid(row=3, column=0, sticky="w", pady=(8, 0))
        tk.Button(row_acciones, text="Ver detalles", command=self._ver_detalles_producto, **btn_style).pack(side="left", padx=(0, 12))
        tk.Button(row_acciones, text="Nuevo producto", command=self._nuevo_producto, **btn_style).pack(side="left", padx=(0, 12))
        tk.Button(row_acciones, text="Editar Producto", command=self._editar_producto, **btn_style).pack(side="left", padx=(0, 12))
        tk.Button(row_acciones, text="Eliminar producto", command=self._eliminar_producto, bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 10), cursor="hand2").pack(side="left")

    def _cargar_tabla(self):
        rows = self.modelo.listar()
        self._datos_actuales = list(rows)
        for i in self.tree.get_children():
            self.tree.delete(i)
        for r in self._datos_actuales:
            self.tree.insert("", "end", values=(r[0], r[1], r[2], f"{float(r[3]):.2f}"))
        self._actualizar_indicador_orden()

    def _sort_by(self, col_key):
        """Ordena por la columna clicada; mismo clic alterna ascendente/descendente."""
        idx = {"id": 0, "marca": 1, "stock": 2, "precio": 3}.get(col_key, 0)
        if self._sort_col == col_key:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col_key
            self._sort_asc = True
        numeric = idx in (0, 2, 3)
        key = (lambda p: (p[idx] if numeric else str(p[idx]).lower())) if idx != 3 else (lambda p: float(p[idx]))
        self._datos_actuales.sort(key=key, reverse=not self._sort_asc)
        for i in self.tree.get_children():
            self.tree.delete(i)
        for p in self._datos_actuales:
            self.tree.insert("", "end", values=(p[0], p[1], p[2], f"{float(p[3]):.2f}"))
        self._actualizar_indicador_orden()

    def _actualizar_indicador_orden(self):
        for col, nombre in self._heading_texts.items():
            suf = " ▲" if self._sort_col == col and self._sort_asc else (" ▼" if self._sort_col == col else "")
            self.tree.heading(col, text=nombre + suf, command=lambda c=col: self._sort_by(c))

    def _guardar_umbral(self):
        try:
            v = int(self.var_umbral.get().strip())
            if v < 1 or v > 1000:
                messagebox.showwarning("Umbral", "Ingrese un valor entre 1 y 1000.")
                return
            set_umbral_stock_bajo(v)
            messagebox.showinfo("Inventario", f"Umbral de alerta guardado: {v} unidades.")
        except ValueError:
            messagebox.showwarning("Umbral", "Ingrese un número válido.")

    def _registrar_ingreso(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Inventario", "Seleccione un producto de la lista.")
            return
        item = self.tree.item(sel[0], "values")
        if len(item) < 4:
            return
        try:
            producto_id = int(item[0])
            cantidad = int(self.var_cantidad.get() or "0")
        except ValueError:
            messagebox.showwarning("Inventario", "La cantidad debe ser un número entero.")
            return
        if cantidad < 1:
            messagebox.showwarning("Inventario", "La cantidad a ingresar debe ser al menos 1.")
            return
        marca = item[1]
        if self.modelo.registrar_ingreso(producto_id, cantidad):
            messagebox.showinfo("Inventario", f"Ingreso registrado: {marca} +{cantidad} unidad(es). Stock actualizado.")
            self.var_cantidad.set("")
            self._cargar_tabla()
        else:
            messagebox.showerror("Inventario", "No se pudo registrar el ingreso.")

    def _nuevo_producto(self):
        win = tk.Toplevel(self)
        win.title("Nuevo producto")
        win.geometry("450x580")
        win.minsize(400, 540)
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg=self.COL_CARD)
        f = tk.Frame(win, bg=self.COL_CARD, padx=24, pady=20)
        f.pack(fill="both", expand=True)
        tk.Label(f, text="Alta de producto en el sistema", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 16))
        var_marca = tk.StringVar()
        var_stock = tk.StringVar()
        var_precio = tk.StringVar()
        var_proveedor = tk.StringVar()
        tk.Label(f, text="Marca / Descripción:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        tk.Entry(f, textvariable=var_marca, font=("Segoe UI", 11)).pack(fill="x", pady=(4, 12))
        tk.Label(f, text="Stock inicial:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        tk.Entry(f, textvariable=var_stock, font=("Segoe UI", 11)).pack(fill="x", pady=(4, 12))
        tk.Label(f, text="Precio de venta:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        tk.Entry(f, textvariable=var_precio, font=("Segoe UI", 11)).pack(fill="x", pady=(4, 12))
        tk.Label(f, text="Proveedor:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        tk.Entry(f, textvariable=var_proveedor, font=("Segoe UI", 11)).pack(fill="x", pady=(4, 12))
        tk.Label(f, text="Cantidad:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        combo_um = ttk.Combobox(f, values=UNIDADES_MEDIDA, state="readonly", font=("Segoe UI", 11), width=18)
        combo_um.set("Unidad")
        combo_um.pack(fill="x", pady=(4, 16))

        def guardar():
            marca = var_marca.get().strip()
            if not marca:
                messagebox.showwarning("Datos", "Marca / Descripción es obligatorio.", parent=win)
                return
            proveedor = var_proveedor.get().strip()
            if not proveedor:
                messagebox.showwarning("Datos", "Proveedor es obligatorio.", parent=win)
                return
            try:
                stock = int(var_stock.get() or "0")
                precio = float(var_precio.get() or "0")
            except ValueError:
                messagebox.showerror("Datos", "Stock y Precio deben ser números válidos.", parent=win)
                return
            if stock < 0:
                messagebox.showerror("Datos", "El stock no puede ser un valor negativo.", parent=win)
                return
            if precio < 0:
                messagebox.showerror("Datos", "El precio no puede ser un valor negativo.", parent=win)
                return
            um = (combo_um.get() or "Unidad").strip() or "Unidad"
            if self.modelo.guardar(marca, stock, precio, proveedor, um):
                messagebox.showinfo("Éxito", "Producto dado de alta. Aparecerá en la lista.", parent=win)
                win.destroy()
                self._cargar_tabla()
            else:
                messagebox.showerror("Error", "No se pudo guardar el producto.", parent=win)

        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat", "font": ("Segoe UI", 10, "bold"), "cursor": "hand2"}
        tk.Button(f, text="Guardar", command=guardar, **btn_style).pack(fill="x", pady=(8, 0))
        tk.Button(f, text="Cancelar", command=win.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 10), cursor="hand2").pack(fill="x", pady=(8, 0))

    def _ver_detalles_producto(self):
        """Muestra ventana con detalles del producto. Solo Administrador puede modificar."""
        try:
            datos = self._obtener_seleccion()
        except Exception as e:
            messagebox.showerror("Error", f"Error al obtener selección:\n{e}")
            return
        if not datos:
            messagebox.showwarning("Inventario", "Seleccione un producto de la lista para ver sus detalles.")
            return
        id_prod = datos[0]
        try:
            detalle = self.modelo.obtener_por_id(id_prod)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar el producto:\n{e}")
            return
        if not detalle:
            messagebox.showerror("Error", "No se pudo cargar los detalles del producto.")
            return
        id_p, marca, stock, precio, fecha_ingreso, proveedor = detalle[:6]
        unidad_medida = detalle[6] if len(detalle) > 6 else "Unidad"
        es_admin = (str(self.rol_actual).strip().lower() == "administrador")

        win = tk.Toplevel(self)
        win.title("Detalles de producto")
        win.geometry("480x560")
        win.minsize(420, 520)
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg=self.COL_CARD)

        # Contenedor con scroll para mostrar todo el contenido
        canvas = tk.Canvas(win, bg=self.COL_CARD, highlightthickness=0)
        scrollbar = ttk.Scrollbar(win, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg=self.COL_CARD)
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True, padx=(20, 0), pady=20)
        scrollbar.pack(side="right", fill="y", padx=(0, 20), pady=20)

        def _on_mousewheel(event):
            try:
                delta = getattr(event, "delta", 0) or 0
                canvas.yview_scroll(int(-1 * (delta / 120)), "units")
            except (AttributeError, TypeError, ZeroDivisionError):
                pass

        def _cerrar_detalles():
            try:
                canvas.unbind_all("<MouseWheel>")
            except Exception:
                pass
            win.destroy()

        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        win.protocol("WM_DELETE_WINDOW", _cerrar_detalles)

        f = tk.Frame(scroll_frame, bg=self.COL_CARD, padx=24, pady=20)
        f.pack(fill="both", expand=True)

        tk.Label(f, text="Detalles del producto", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(0, 14))

        def _fila_label(lbl, valor):
            r = tk.Frame(f, bg=self.COL_CARD)
            r.pack(fill="x", pady=(0, 10))
            tk.Label(r, text=lbl + ":", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10), width=28, anchor="w").pack(side="left")
            tk.Label(r, text=str(valor or "—"), bg=self.COL_CARD, fg=self.COL_TEXT, font=("Segoe UI", 11)).pack(side="left", padx=(8, 0))

        def _fila_entry(lbl, valor):
            r = tk.Frame(f, bg=self.COL_CARD)
            r.pack(fill="x", pady=(0, 10))
            tk.Label(r, text=lbl + ":", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10), width=28, anchor="w").pack(side="left")
            v = tk.StringVar(value=str(valor or ""))
            e = tk.Entry(r, textvariable=v, font=("Segoe UI", 11), bg="white" if es_admin else "#f0f0f0", state="normal" if es_admin else "readonly")
            e.pack(side="left", fill="x", expand=True, padx=(8, 0))
            return v

        def _fila_combo_cantidad(lbl, valor, editable=True):
            r = tk.Frame(f, bg=self.COL_CARD)
            r.pack(fill="x", pady=(0, 10))
            tk.Label(r, text=lbl + ":", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10), width=28, anchor="w").pack(side="left")
            c = ttk.Combobox(r, values=UNIDADES_MEDIDA, state="readonly" if editable else "disabled", font=("Segoe UI", 11), width=18)
            c.set(str(valor or "Unidad"))
            c.pack(side="left", padx=(8, 0))
            return c

        if fecha_ingreso:
            f_fecha = fecha_ingreso
            if hasattr(f_fecha, "strftime"):
                fecha_txt = f_fecha.strftime("%d/%m/%Y")
            elif hasattr(f_fecha, "date"):
                fecha_txt = f_fecha.date().strftime("%d/%m/%Y")
            else:
                fecha_txt = str(f_fecha)[:10] if f_fecha else "—"
        else:
            fecha_txt = "—"

        _fila_label("ID del producto", id_p)
        var_marca = _fila_entry("Nombre / Marca", marca)
        _fila_label("Fecha de ingreso a inventario", fecha_txt)
        var_stock = _fila_entry("Stock actual", stock)
        var_precio = _fila_entry("Precio", f"{float(precio or 0):.2f}")
        var_proveedor = _fila_entry("Proveedor", proveedor or "")
        combo_cantidad = _fila_combo_cantidad("Cantidad", unidad_medida or "Unidad", editable=es_admin)

        def guardar():
            if not es_admin:
                return
            marca_n = var_marca.get().strip()
            if not marca_n:
                messagebox.showwarning("Datos", "El nombre/marca es obligatorio.", parent=win)
                return
            try:
                stock_n = int(var_stock.get() or "0")
                precio_n = float(str(var_precio.get()).replace(",", ".") or "0")
            except ValueError:
                messagebox.showerror("Datos", "Stock y Precio deben ser números válidos.", parent=win)
                return
            if stock_n < 0 or precio_n < 0:
                messagebox.showerror("Datos", "Stock y Precio no pueden ser negativos.", parent=win)
                return
            proveedor_n = var_proveedor.get().strip()
            if not proveedor_n:
                messagebox.showwarning("Datos", "Proveedor es obligatorio.", parent=win)
                return
            um = (combo_cantidad.get() or "Unidad").strip() or "Unidad"
            if self.modelo.actualizar(id_prod, marca_n, stock_n, precio_n, proveedor_n, um):
                messagebox.showinfo("Éxito", "Producto actualizado.", parent=win)
                _cerrar_detalles()
                self._cargar_tabla()
            else:
                messagebox.showerror("Error", "No se pudo actualizar.", parent=win)

        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat", "font": ("Segoe UI", 10, "bold"), "cursor": "hand2"}
        if es_admin:
            tk.Button(f, text="Guardar cambios", command=guardar, **btn_style).pack(fill="x", pady=(16, 8))
            tk.Label(f, text="(Solo Administrador puede modificar)", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        else:
            tk.Label(f, text="(Solo el Administrador puede modificar los datos)", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 0))
        tk.Button(f, text="Cerrar", command=_cerrar_detalles, bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 10), cursor="hand2").pack(fill="x", pady=(12, 0))

    def _obtener_seleccion(self):
        """Devuelve (id, marca, stock, precio) del ítem seleccionado o None."""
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

    def _editar_producto(self):
        try:
            datos = self._obtener_seleccion()
        except Exception as e:
            messagebox.showerror("Error", f"Error al obtener selección:\n{e}")
            return
        if not datos:
            messagebox.showwarning("Inventario", "Seleccione un producto de la lista para editar.")
            return
        id_prod, marca_actual, stock_actual, precio_actual = datos
        try:
            detalle = self.modelo.obtener_por_id(id_prod)
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo cargar el producto:\n{e}")
            return
        proveedor_actual = detalle[5] if detalle and len(detalle) > 5 else ""
        unidad_actual = detalle[6] if detalle and len(detalle) > 6 else "Unidad"
        win = tk.Toplevel(self)
        win.title("Editar producto")
        win.geometry("440x420")
        win.minsize(400, 400)
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg=self.COL_CARD)
        f = tk.Frame(win, bg=self.COL_CARD, padx=24, pady=20)
        f.pack(fill="both", expand=True)
        tk.Label(f, text="Editar producto (ID: %s)" % id_prod, bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 16))
        var_marca = tk.StringVar(value=marca_actual)
        var_stock = tk.StringVar(value=str(stock_actual))
        var_precio = tk.StringVar(value=str(precio_actual))
        var_proveedor = tk.StringVar(value=str(proveedor_actual or ""))
        tk.Label(f, text="Marca / Descripción:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        tk.Entry(f, textvariable=var_marca, font=("Segoe UI", 11)).pack(fill="x", pady=(4, 12))
        tk.Label(f, text="Stock actual:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        tk.Entry(f, textvariable=var_stock, font=("Segoe UI", 11)).pack(fill="x", pady=(4, 12))
        tk.Label(f, text="Precio de venta:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        tk.Entry(f, textvariable=var_precio, font=("Segoe UI", 11)).pack(fill="x", pady=(4, 12))
        tk.Label(f, text="Proveedor:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        tk.Entry(f, textvariable=var_proveedor, font=("Segoe UI", 11)).pack(fill="x", pady=(4, 12))
        tk.Label(f, text="Cantidad:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        combo_um_edit = ttk.Combobox(f, values=UNIDADES_MEDIDA, state="readonly", font=("Segoe UI", 11), width=18)
        combo_um_edit.set(unidad_actual or "Unidad")
        combo_um_edit.pack(fill="x", pady=(4, 16))

        def guardar():
            marca = var_marca.get().strip()
            if not marca:
                messagebox.showwarning("Datos", "Marca / Descripción es obligatorio.", parent=win)
                return
            proveedor = var_proveedor.get().strip()
            if not proveedor:
                messagebox.showwarning("Datos", "Proveedor es obligatorio.", parent=win)
                return
            try:
                stock = int(var_stock.get() or "0")
                precio = float(var_precio.get() or "0")
            except ValueError:
                messagebox.showerror("Datos", "Stock y Precio deben ser números válidos.", parent=win)
                return
            if stock < 0:
                messagebox.showerror("Datos", "El stock no puede ser un valor negativo.", parent=win)
                return
            if precio < 0:
                messagebox.showerror("Datos", "El precio no puede ser un valor negativo.", parent=win)
                return
            um_edit = (combo_um_edit.get() or "Unidad").strip() or "Unidad"
            if self.modelo.actualizar(id_prod, marca, stock, precio, proveedor, um_edit):
                messagebox.showinfo("Éxito", "Producto actualizado.", parent=win)
                win.destroy()
                self._cargar_tabla()
            else:
                messagebox.showerror("Error", "No se pudo actualizar el producto.", parent=win)

        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat", "font": ("Segoe UI", 10, "bold"), "cursor": "hand2"}
        tk.Button(f, text="Actualizar", command=guardar, **btn_style).pack(fill="x", pady=(8, 0))
        tk.Button(f, text="Cancelar", command=win.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 10), cursor="hand2").pack(fill="x", pady=(8, 0))

    def _eliminar_producto(self):
        datos = self._obtener_seleccion()
        if not datos:
            messagebox.showwarning("Inventario", "Seleccione un producto de la lista para eliminar.", parent=self.winfo_toplevel())
            return
        id_prod, marca, _, _ = datos
        if not messagebox.askyesno("Confirmar", "¿Eliminar el producto \"%s\" (ID %s)? Esta acción no se puede deshacer." % (marca, id_prod), parent=self.winfo_toplevel()):
            return
        if self.modelo.eliminar(id_prod):
            messagebox.showinfo("Inventario", "Producto eliminado.", parent=self.winfo_toplevel())
            self._cargar_tabla()
        else:
            messagebox.showerror("Inventario", "No se pudo eliminar el producto (puede tener ventas o facturas asociadas).", parent=self.winfo_toplevel())
