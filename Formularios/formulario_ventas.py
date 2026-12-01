import tkinter as tk
from tkinter import ttk, messagebox
from Conexion.conexion_bd import ConexionDB
from Modulo.Ventas import Ventas
from Util.paleta import PALETA_TRACEFLOW


class VentasView(tk.Frame):
    def __init__(self, parent, rol_actual=None, palette=None, id_usuario=None, usuario_id=None, vendedor_id=None,
                 vendedor_nombres=None, vendedor_apellidos=None, **kwargs):
        # 1. CAPTURA DE DATOS MANUAL (Evita el error 'unknown option')
        self.id_usuario = id_usuario or usuario_id or vendedor_id or 1
        self.rol_actual = rol_actual
        self.vendedor_nombres = vendedor_nombres or ""
        self.vendedor_apellidos = vendedor_apellidos or ""

        # 2. LIMPIEZA DE KWARGS
        opciones_extra = ['id_usuario', 'usuario_id', 'vendedor_id', 'vendedor_nombres',
                          'vendedor_apellidos', 'rol_actual', 'palette']
        for clave in opciones_extra:
            kwargs.pop(clave, None)

        # 3. INICIALIZACIÓN SEGURA
        super().__init__(parent, **kwargs)
        self.pack(fill="both", expand=True)

        # Modelos y Configuración Visual
        self.modelo_ventas = Ventas()
        self.cliente_actual = None
        self.carrito = []
        self._productos_lista = []
        self._sort_col = "id"
        self._sort_asc = True

        palette = palette or PALETA_TRACEFLOW
        self.COL_BG = palette.get("COL_BG", "#f1f5f9")
        self.COL_CARD = "#ffffff"
        self.COL_BTN = "#6366f1"
        self.COL_TEXT = palette.get("COL_TEXT", "#1e293b")

        self.var_codigo_cliente = tk.StringVar()
        self.var_cantidad = tk.StringVar(value="")

        self.configure(bg=self.COL_BG)
        self._build_ui()
        self._cargar_productos()

    def _build_ui(self):
        """Interfaz de facturación organizada por paneles."""
        container = tk.Frame(self, bg=self.COL_BG)
        container.pack(fill="both", expand=True)

        # --- Header ---
        header = tk.Frame(container, bg=self.COL_CARD, padx=20, pady=10, relief="flat")
        header.pack(fill="x", pady=(0, 10))
        tk.Label(header, text="🛒 Nueva Facturación", font=("Segoe UI", 14, "bold"),
                 bg=self.COL_CARD, fg=self.COL_TEXT).pack(side="left")

        body = tk.Frame(container, bg=self.COL_BG, padx=20)
        body.pack(fill="both", expand=True)

        # --- Panel Izquierdo (Inventario y Cliente) ---
        left = tk.Frame(body, bg=self.COL_BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        # Sección Cliente y Vendedor: barra de búsqueda fija debajo del título, frame con medida definida
        f_cli = tk.LabelFrame(left, text=" Cliente y Vendedor ", bg=self.COL_CARD, font=("Segoe UI", 9, "bold"),
                              width=480, height=120, padx=12, pady=10)
        f_cli.pack(fill="x", pady=5)
        f_cli.pack_propagate(False)

        # Fila horizontal: buscador a la izquierda, datos del cliente/vendedor a la derecha
        f_fila = tk.Frame(f_cli, bg=self.COL_CARD)
        f_fila.pack(fill="both", expand=True)

        # Izquierda: buscador
        f_buscar = tk.Frame(f_fila, bg=self.COL_CARD)
        f_buscar.pack(side="left", padx=(0, 20))
        tk.Entry(f_buscar, textvariable=self.var_codigo_cliente, width=18).pack(side="left", padx=(0, 8))
        tk.Button(f_buscar, text="🔍 Buscar", command=self._cargar_cliente, bg=self.COL_BTN, fg="white",
                  relief="flat", cursor="hand2", padx=10).pack(side="left")

        # Derecha: datos del cliente y vendedor
        f_datos = tk.Frame(f_fila, bg=self.COL_CARD)
        f_datos.pack(side="right", fill="both", expand=True)
        self.lbl_cliente = tk.Label(f_datos, text="Cliente: Ingrese ID o cédula y busque", bg=self.COL_CARD, fg="#64748b",
                                    font=("Segoe UI", 9), justify="right", wraplength=280)
        self.lbl_cliente.pack(anchor="e")
        self.lbl_vendedor = tk.Label(f_datos, text="", bg=self.COL_CARD, fg="#64748b",
                                    font=("Segoe UI", 9), justify="right")
        self.lbl_vendedor.pack(anchor="e", pady=(2, 0))
        self._actualizar_label_vendedor()

        # Inventario de Productos
        f_prod = tk.LabelFrame(left, text=" Productos Disponibles ", bg=self.COL_CARD)
        f_prod.pack(fill="both", expand=True, pady=5)
        self.tree_prod = ttk.Treeview(f_prod, columns=("id", "marca", "stock", "precio"), show="headings", height=8)
        for col, head in [("id", "ID"), ("marca", "Producto"), ("stock", "Stock"), ("precio", "$ Precio")]:
            self.tree_prod.heading(col, text=head, command=lambda c=col: self._ordenar_productos(c))
            self.tree_prod.column(col, width=50 if col == "id" else 100, anchor="center")
        self.tree_prod.pack(fill="both", expand=True, padx=5, pady=5)

        # Control de Cantidad (vacío al hacer clic, se limpia después de agregar)
        f_add = tk.Frame(f_prod, bg=self.COL_CARD)
        f_add.pack(fill="x", pady=10)
        tk.Label(f_add, text="Cantidad:", bg=self.COL_CARD).pack(side="left", padx=10)
        tk.Entry(f_add, textvariable=self.var_cantidad, width=8, justify="center").pack(side="left", padx=5)
        tk.Button(f_add, text="➕ Agregar", command=self._agregar_al_carrito, bg="#10b981",
                  fg="white", font=("Segoe UI", 9, "bold"), relief="flat").pack(side="left", padx=20)

        # --- Panel Derecho (Carrito y Totales) ---
        right = tk.Frame(body, bg=self.COL_BG, width=350)
        right.pack(side="right", fill="both", expand=False)

        f_car = tk.LabelFrame(right, text=" Carrito ", bg=self.COL_CARD)
        f_car.pack(fill="both", expand=True, pady=5)
        self.tree_car = ttk.Treeview(f_car, columns=("marca", "cant", "sub"), show="headings")
        for col, head in [("marca", "Producto"), ("cant", "Cant"), ("sub", "Subtotal")]:
            self.tree_car.heading(col, text=head)
            self.tree_car.column(col, width=120 if col == "marca" else 60, anchor="center")
        self.tree_car.pack(fill="both", expand=True, padx=5, pady=5)

        self.lbl_total = tk.Label(right, text="TOTAL: $0.00", font=("Segoe UI", 18, "bold"), bg=self.COL_BG)
        self.lbl_total.pack(pady=15)

        self.btn_generar = tk.Button(right, text="✅ Generar Fact.", command=self._registrar_venta,
                                    bg=self.COL_BTN, fg="white", font=("Segoe UI", 12, "bold"), height=2, relief="flat")
        self.btn_generar.pack(fill="x", pady=5)

    def _cargar_productos(self):
        """Usa id_producto según esquema descriptivo."""
        conexion = ConexionDB.obtener_conexion()
        if not conexion: return
        try:
            cursor = conexion.cursor()
            cursor.execute("SELECT id_producto, marca, stock, precio FROM vita_manager_bd.producto WHERE stock > 0")
            self._productos_lista = list(cursor.fetchall())
        finally:
            conexion.close()
        self._aplicar_orden_productos()

    def _ordenar_productos(self, col):
        """Alterna orden ascendente/descendente al hacer clic en el encabezado."""
        if self._sort_col == col:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col
            self._sort_asc = True
        self._aplicar_orden_productos()

    def _aplicar_orden_productos(self):
        """Ordena _productos_lista y refresca la tabla con indicador en encabezados."""
        if not self._productos_lista:
            return
        heads = {"id": "ID", "marca": "Producto", "stock": "Stock", "precio": "$ Precio"}
        idx = {"id": 0, "marca": 1, "stock": 2, "precio": 3}[self._sort_col]
        rev = not self._sort_asc
        self._productos_lista.sort(key=lambda r: r[idx] if isinstance(r[idx], (int, float)) else str(r[idx] or ""), reverse=rev)
        for c, txt in heads.items():
            suf = " ▲" if c == self._sort_col and self._sort_asc else (" ▼" if c == self._sort_col else "")
            self.tree_prod.heading(c, text=txt + suf)
        for i in self.tree_prod.get_children():
            self.tree_prod.delete(i)
        for r in self._productos_lista:
            self.tree_prod.insert("", "end", values=r)

    def _actualizar_label_vendedor(self):
        """Muestra nombre del vendedor en sesión según su registro."""
        nom = f"{self.vendedor_nombres or ''} {self.vendedor_apellidos or ''}".strip()
        if nom:
            self.lbl_vendedor.config(text=f"Vendedor: {nom}", fg="#6366f1")
        else:
            self.lbl_vendedor.config(text="Vendedor: (sesión activa)", fg="#94a3b8")

    def _cargar_cliente(self):
        """Busca cliente por ID o cédula y muestra todos sus datos."""
        cod = self.var_codigo_cliente.get().strip()
        if not cod:
            messagebox.showwarning("Cliente", "Ingrese ID o cédula para buscar.", parent=self.winfo_toplevel())
            return
        cliente = self.modelo_ventas.obtener_cliente_por_codigo(cod)
        if cliente:
            self.cliente_actual = cliente
            # id_cliente, cedula, nombres, apellidos, telefono, direccion
            nom = f"{cliente[2] or ''} {cliente[3] or ''}".strip()
            lineas = [f"👤 {nom}", f"Cédula: {cliente[1] or '—'}"]
            if len(cliente) > 4 and cliente[4]:
                lineas.append(f"Tel: {cliente[4]}")
            if len(cliente) > 5 and cliente[5]:
                lineas.append(f"Dir: {cliente[5][:40]}{'…' if len(str(cliente[5] or '')) > 40 else ''}")
            self.lbl_cliente.config(text="\n".join(lineas), fg="#10b981")
        else:
            self.cliente_actual = None
            self.lbl_cliente.config(text="❌ Cliente no encontrado", fg="#ef4444")

    def _agregar_al_carrito(self):
        sel = self.tree_prod.selection()
        if not sel: return
        item = self.tree_prod.item(sel[0], "values")
        id_p, marca, stock, precio = int(item[0]), item[1], int(item[2]), float(item[3])

        txt_cant = self.var_cantidad.get().strip()
        if not txt_cant:
            messagebox.showwarning("Cantidad", "Ingrese la cantidad a agregar.", parent=self.winfo_toplevel())
            return
        try:
            cant = int(txt_cant)
            if cant <= 0 or cant > stock: raise ValueError
        except ValueError:
            messagebox.showwarning("Cantidad", "Cantidad no válida. Debe ser un número entre 1 y el stock disponible.", parent=self.winfo_toplevel())
            return

        subtotal = round(cant * precio, 2)
        self.carrito.append((id_p, marca, cant, precio, subtotal))
        self.tree_car.insert("", "end", values=(marca, cant, f"${subtotal:.2f}"))
        self.var_cantidad.set("")  # Vacío tras agregar para el siguiente producto
        self._actualizar_total()

    def _actualizar_total(self):
        total = sum(item[4] for item in self.carrito)
        self.lbl_total.config(text=f"TOTAL: ${total:.2f}")

    def _registrar_venta(self):
        """Genera la factura, la registra y envía a Facturas para revisión y proceso."""
        if not self.cliente_actual or not self.carrito:
            messagebox.showwarning("Datos incompletos", "Seleccione un cliente y agregue productos al carrito.", parent=self.winfo_toplevel())
            return

        self.btn_generar.config(state="disabled")
        try:
            res = self.modelo_ventas.registrar_pedido_completo(
                self.cliente_actual[0],
                self.carrito,
                self.id_usuario
            )

            if res and isinstance(res, tuple) and len(res) >= 2 and res[0]:
                codigo_factura = res[1]
                messagebox.showinfo("Éxito", f"Se generó la factura {codigo_factura} correctamente.", parent=self.winfo_toplevel())
                self._limpiar_todo()
                self._ir_a_facturas()
            elif res and isinstance(res, tuple) and len(res) >= 2:
                msg = res[2] if len(res) >= 3 and res[2] else res[1]
                messagebox.showerror("Error", f"No se generó la factura.\n{msg}", parent=self.winfo_toplevel())
                self.btn_generar.config(state="normal")
            else:
                msg = res[2] if res and isinstance(res, tuple) and len(res) >= 3 else "No se pudo generar la factura. Verifique caja abierta y stock."
                messagebox.showerror("Error", f"No se generó la factura.\n{msg}", parent=self.winfo_toplevel())
                self.btn_generar.config(state="normal")
        except Exception:
            self.btn_generar.config(state="normal")
            raise

    def _ir_a_facturas(self):
        """Cambia al módulo Facturas para revisión y proceso de la factura generada."""
        top = self.winfo_toplevel()
        if hasattr(top, "show_view"):
            top.show_view("Facturas")

    def _limpiar_todo(self):
        self.carrito = []
        for i in self.tree_car.get_children(): self.tree_car.delete(i)
        self.cliente_actual = None
        self.var_codigo_cliente.set("")
        self.var_cantidad.set("")
        self.lbl_cliente.config(text="Cliente: Ingrese ID o cédula y busque", fg="#64748b")
        self.lbl_total.config(text="TOTAL: $0.00")
        self._cargar_productos()