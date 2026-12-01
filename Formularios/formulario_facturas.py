import os
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from Util.paleta import PALETA_TRACEFLOW
from Modulo.Facturas import Facturas
from Modulo.Ventas import Ventas
from Modulo.Productos import Productos
from Modulo.Abonos import Abonos

CARPETA_COMPROBANTES = "comprobantes"


class FacturasView(tk.Frame):
    def __init__(self, parent, rol_actual=None, palette=None, usuario_id=None):
        super().__init__(parent)
        self.pack(fill="both", expand=True)
        self.rol_actual = rol_actual
        self.usuario_id = usuario_id

        palette = palette or PALETA_TRACEFLOW
        self.COL_BG = palette.get("COL_BG", PALETA_TRACEFLOW["COL_BG"])
        self.COL_PANEL = palette.get("COL_PANEL", PALETA_TRACEFLOW["COL_PANEL"])
        self.COL_CARD = palette.get("COL_CARD", PALETA_TRACEFLOW["COL_CARD"])
        self.COL_TEXT = palette.get("COL_TEXT", PALETA_TRACEFLOW["COL_TEXT"])
        self.COL_MUTED = palette.get("COL_MUTED", PALETA_TRACEFLOW["COL_MUTED"])
        self.COL_BTN = palette.get("COL_BTN", PALETA_TRACEFLOW.get("COL_BTN", "#6366f1"))

        self.modelo_facturas = Facturas()
        self.modelo_ventas = Ventas()
        self.modelo_productos = Productos()
        self.modelo_abonos = Abonos()

        self._build_ui()
        self._cargar_lista()

    def _build_ui(self):
        root = tk.Frame(self, bg=self.COL_BG)
        root.pack(fill="both", expand=True)
        root.grid_rowconfigure(1, weight=1)
        root.grid_columnconfigure(0, weight=1)

        header = tk.Frame(root, bg=self.COL_PANEL, padx=16, pady=12)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        tk.Label(
            header, text="Módulo: Facturas",
            bg=self.COL_PANEL, fg=self.COL_TEXT,
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w")

        body = tk.Frame(root, bg=self.COL_BG)
        body.grid(row=1, column=0, sticky="nsew", padx=20, pady=20)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat",
                     "font": ("Segoe UI", 10, "bold"), "cursor": "hand2"}

        card = tk.Frame(body, bg=self.COL_CARD, padx=14, pady=14)
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)
        tk.Label(card, text="Listado de facturas", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 11, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 8))

        frame_tabla = tk.Frame(card, bg=self.COL_CARD)
        frame_tabla.grid(row=1, column=0, sticky="nsew")
        frame_tabla.grid_rowconfigure(0, weight=1)
        frame_tabla.grid_columnconfigure(0, weight=1)
        cols = ("id", "codigo", "cliente", "fecha", "total", "estado")
        self.tree = ttk.Treeview(frame_tabla, columns=cols, show="headings", height=12)
        scroll = ttk.Scrollbar(frame_tabla, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        for c in cols:
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=120, minwidth=60)
        self.tree.column("cliente", width=180, minwidth=100)
        self.tree.column("fecha", width=140, minwidth=80)

        row_btn = tk.Frame(card, bg=self.COL_CARD)
        row_btn.grid(row=2, column=0, sticky="w", pady=(12, 0))
        tk.Button(row_btn, text="Actualizar", command=self._cargar_lista, **btn_style).pack(side="left", padx=(0, 8))
        tk.Button(row_btn, text="Ver detalle", command=self._ver_detalle, **btn_style).pack(side="left", padx=(0, 8))
        tk.Button(row_btn, text="Pagar factura", command=self._pagar_factura, **btn_style).pack(side="left", padx=(0, 8))
        tk.Button(row_btn, text="Registrar abono", command=self._registrar_abono, **btn_style).pack(side="left", padx=(0, 8))
        if self.rol_actual and str(self.rol_actual).lower() == "administrador":
            tk.Button(row_btn, text="Acciones factura", command=self._acciones_factura,
                      bg="#6366f1", fg="white", relief="flat", font=("Segoe UI", 10, "bold"), cursor="hand2").pack(side="left")

        self.tree.bind("<Double-1>", lambda e: self._ver_detalle())

    def _obtener_factura_seleccionada(self):
        """Devuelve (factura_id, codigo, estado) o None si no hay selección."""
        sel = self.tree.selection()
        if not sel:
            return None
        item = self.tree.item(sel[0], "values")
        if len(item) < 6:
            return None
        return (int(item[0]), item[1], item[5])

    def _pagar_factura(self):
        """Abre diálogo para pagar la factura completa (efectivo, transferencia, tarjeta)."""
        r = self._obtener_factura_seleccionada()
        if not r:
            messagebox.showwarning("Pagar factura", "Seleccione una factura de la lista.")
            return
        factura_id, codigo, estado = r
        if str(estado).lower() == "pagada":
            messagebox.showinfo("Pagar factura", "Esta factura ya está pagada.")
            return
        if str(estado).lower() == "anulada":
            messagebox.showwarning("Pagar factura", "No se pueden pagar facturas anuladas.")
            return
        saldo = self.modelo_abonos.saldo_pendiente(factura_id)
        if saldo is None or saldo <= 0:
            messagebox.showinfo("Pagar factura", "La factura no tiene saldo pendiente.")
            return

        from Modulo.Caja import puede_operar_caja
        ok_caja, msg_caja = puede_operar_caja()
        if not ok_caja:
            messagebox.showerror("Caja", msg_caja)
            return

        win = tk.Toplevel(self)
        win.title(f"Pagar factura {codigo}")
        win.geometry("440x320")
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg=self.COL_CARD)
        f = tk.Frame(win, bg=self.COL_CARD, padx=24, pady=20)
        f.pack(fill="both", expand=True)

        tk.Label(f, text=f"Factura: {codigo}", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 4))
        tk.Label(f, text=f"Monto a pagar: ${saldo:.2f}", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 11)).pack(anchor="w", pady=(0, 12))
        tk.Label(f, text="Método de pago:", bg=self.COL_CARD, fg=self.COL_MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w")
        var_metodo = tk.StringVar(value="Efectivo")
        combo = ttk.Combobox(f, textvariable=var_metodo,
                             values=["Efectivo", "Transferencia", "Tarjeta de crédito", "Otro"],
                             state="readonly", width=28, font=("Segoe UI", 10))
        combo.pack(fill="x", pady=4)
        tk.Label(f, text="Transferencia: adjunte comprobante. Tarjeta: adjunte voucher.",
                 bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 4))
        var_ruta = [None]
        lbl_archivo = tk.Label(f, text="Ningún archivo seleccionado.", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9))
        lbl_archivo.pack(anchor="w")

        def pedir_archivo():
            ruta = filedialog.askopenfilename(title="Seleccionar comprobante/voucher",
                                             filetypes=[("Todos", "*.*"), ("PDF", "*.pdf"), ("Imágenes", "*.png *.jpg *.jpeg")])
            if ruta:
                var_ruta[0] = ruta
                lbl_archivo.config(text=f"Archivo: {os.path.basename(ruta)}")

        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat", "font": ("Segoe UI", 10, "bold"), "cursor": "hand2"}
        tk.Button(f, text="Seleccionar comprobante / voucher", command=pedir_archivo, **btn_style).pack(anchor="w", pady=(4, 16))

        def confirmar():
            metodo = var_metodo.get().strip()
            if not metodo:
                messagebox.showwarning("Pago", "Seleccione el método de pago.", parent=win)
                return
            if metodo.lower() in ("transferencia", "tarjeta de crédito", "tarjeta") and not var_ruta[0]:
                messagebox.showwarning("Pago", "Para Transferencia o Tarjeta debe adjuntar el comprobante o voucher.", parent=win)
                return
            comprobante_ruta = None
            if var_ruta[0] and metodo.lower() in ("transferencia", "tarjeta de crédito", "tarjeta"):
                es_trans = "transferencia" in metodo.lower()
                comprobante_ruta = self._guardar_comprobante_archivo(factura_id, codigo, var_ruta[0], es_trans)
            metodo_db = "Tarjeta" if "tarjeta" in metodo.lower() else (metodo if metodo != "Tarjeta de crédito" else "Tarjeta")
            r = self.modelo_facturas.marcar_pagada(factura_id, metodo_db, comprobante_ruta, getattr(self, "usuario_id", None))
            if r is True:
                messagebox.showinfo("Pago", f"Factura {codigo} pagada correctamente.")
                win.destroy()
                self._cargar_lista()
            else:
                msg = r[1] if isinstance(r, tuple) and len(r) > 1 else "No se pudo registrar el pago."
                messagebox.showerror("Pago", msg, parent=win)

        tk.Button(f, text="Confirmar pago", command=confirmar, **btn_style).pack(fill="x", pady=(4, 8))
        tk.Button(f, text="Cancelar", command=win.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT,
                  relief="flat", cursor="hand2").pack(fill="x")

    def _registrar_abono(self):
        """Abre diálogo para registrar abono a la factura seleccionada. Reduce el saldo pendiente."""
        r = self._obtener_factura_seleccionada()
        if not r:
            messagebox.showwarning("Abono", "Seleccione una factura de la lista.")
            return
        factura_id, codigo, estado = r
        if str(estado).lower() == "pagada":
            messagebox.showinfo("Abono", "Esta factura ya está pagada.")
            return
        if str(estado).lower() == "anulada":
            messagebox.showwarning("Abono", "No se pueden registrar abonos a facturas anuladas.")
            return

        saldo = self.modelo_abonos.saldo_pendiente(factura_id)
        if saldo is None or saldo <= 0:
            messagebox.showinfo("Abono", "La factura no tiene saldo pendiente.")
            return

        factura = self.modelo_facturas.obtener_por_id(factura_id)
        total_factura = float(factura[4]) if factura and len(factura) > 4 else 0

        win = tk.Toplevel(self)
        win.title(f"Registrar abono - {codigo}")
        win.geometry("420x280")
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg=self.COL_CARD)
        f = tk.Frame(win, bg=self.COL_CARD, padx=24, pady=20)
        f.pack(fill="both", expand=True)

        tk.Label(f, text=f"Factura: {codigo}", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        tk.Label(f, text=f"Total factura: ${total_factura:.2f}", bg=self.COL_CARD, fg=self.COL_MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w")
        tk.Label(f, text=f"Saldo pendiente: ${saldo:.2f}", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 12))
        tk.Label(f, text="Monto a abonar:", bg=self.COL_CARD, fg=self.COL_MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 0))
        var_monto = tk.StringVar(value=f"{saldo:.2f}")
        entry_monto = tk.Entry(f, textvariable=var_monto, font=("Segoe UI", 12), width=12)
        entry_monto.pack(anchor="w", pady=(4, 16))
        entry_monto.focus()

        def guardar():
            try:
                monto = float(var_monto.get().replace(",", ".").strip())
            except ValueError:
                messagebox.showerror("Abono", "Ingrese un monto numérico válido.", parent=win)
                return
            if monto <= 0:
                messagebox.showerror("Abono", "El monto debe ser mayor a cero.", parent=win)
                return
            if monto > saldo:
                messagebox.showerror("Abono", f"El monto no puede superar el saldo pendiente (${saldo:.2f}).", parent=win)
                return
            resultado = self.modelo_abonos.registrar_abono_a_factura(factura_id, monto)
            if isinstance(resultado, tuple) and len(resultado) >= 2:
                if resultado[0] is None:
                    messagebox.showerror("Abono", resultado[1], parent=win)
                else:
                    abono_id, abono_codigo, nuevo_saldo = resultado[0], resultado[1], resultado[2]
                    msg = f"Abono {abono_codigo} registrado.\nNuevo saldo: ${nuevo_saldo:.2f}"
                    if nuevo_saldo <= 0:
                        msg += "\nLa factura ha sido marcada como pagada."
                    messagebox.showinfo("Abono", msg, parent=win)
                    win.destroy()
                    self._cargar_lista()
            else:
                messagebox.showerror("Abono", "Error al registrar.", parent=win)

        tk.Button(f, text="Registrar abono", command=guardar, bg=self.COL_BTN, fg="white",
                  relief="flat", font=("Segoe UI", 10, "bold"), cursor="hand2", padx=16, pady=8).pack(anchor="w", pady=(0, 8))
        tk.Button(f, text="Cancelar", command=win.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT,
                  relief="flat", cursor="hand2").pack(anchor="w")

    def _acciones_factura(self):
        """Abre diálogo con opciones: Cambiar productos, Devolución/cambio, Eliminar por completo."""
        r = self._obtener_factura_seleccionada()
        if not r:
            messagebox.showwarning("Factura", "Seleccione una factura de la lista.")
            return
        factura_id, codigo, estado = r
        self._mostrar_dialogo_acciones(factura_id, codigo, estado)

    def _mostrar_dialogo_acciones(self, factura_id, codigo, estado, cerrar_detalle=None):
        """Muestra el diálogo de acciones (Cambiar productos, Devolución, Eliminar por completo). cerrar_detalle=callable para cerrar ventana de detalle."""
        if str(estado).lower() == "anulada":
            messagebox.showinfo("Factura", "Esta factura ya está anulada. No hay acciones disponibles.")
            return
        win = tk.Toplevel(self)
        win.title(f"Acciones sobre factura {codigo}")
        win.geometry("460x400")
        win.minsize(420, 380)
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg=self.COL_CARD)
        f = tk.Frame(win, bg=self.COL_CARD, padx=24, pady=24)
        f.pack(fill="both", expand=True)
        tk.Label(f, text=f"Factura: {codigo}", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 12, "bold")).pack(pady=(0, 16))
        tk.Label(f, text="¿Qué desea hacer?", bg=self.COL_CARD, fg=self.COL_MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(0, 12))
        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat",
                     "font": ("Segoe UI", 10, "bold"), "cursor": "hand2"}
        def cerrar():
            win.destroy()
            if cerrar_detalle:
                cerrar_detalle()
        # Cambiar productos: permitido en facturas pagadas o pendientes de pago (en pendientes solo para cambio de producto, ej. dañado)
        estado_low = str(estado).lower() if estado else ""
        if estado_low not in ("anulada",):
            tk.Button(f, text="Cambiar productos (modificar pedido)", command=lambda: (cerrar(), self._abrir_cambiar_productos(factura_id, codigo)),
                     **btn_style).pack(fill="x", pady=4)
        tk.Button(f, text="Devolución / cambio (devolver cantidades)", command=lambda: (cerrar(), self._abrir_devolucion_cambio(factura_id, codigo)),
                 **btn_style).pack(fill="x", pady=4)
        tk.Button(f, text="Eliminar por completo (anular factura)", command=lambda: (cerrar(), self._eliminar_por_completo(factura_id, codigo)),
                 bg="#dc2626", fg="white", relief="flat", font=("Segoe UI", 10, "bold"), cursor="hand2").pack(fill="x", pady=4)
        tk.Button(f, text="Cancelar", command=win.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT,
                 relief="flat", cursor="hand2").pack(fill="x", pady=(12, 0))

    def _eliminar_por_completo(self, factura_id, codigo):
        """Anula la factura y devuelve todo el stock. Requiere caja abierta."""
        if not messagebox.askyesno("Eliminar por completo", f"¿Anular la factura {codigo}?\nSe devolverá todo el stock y la factura quedará como anulada."):
            return
        factura = self.modelo_facturas.obtener_por_id(factura_id)
        if factura and len(factura) >= 4 and factura[3] is not None:
            from datetime import date
            f_fecha = factura[3]
            hoy = date.today()
            fecha_factura = f_fecha.date() if hasattr(f_fecha, "date") else (f_fecha if isinstance(f_fecha, date) else date.fromisoformat(str(f_fecha)[:10]))
            if fecha_factura == hoy:
                from Modulo.Caja import puede_operar_caja
                ok_caja, msg_caja = puede_operar_caja()
                if not ok_caja:
                    messagebox.showerror("Caja", msg_caja)
                    return
        r = self.modelo_facturas.anular(factura_id, getattr(self, "usuario_id", None))
        if r is True:
            messagebox.showinfo("Factura", f"Factura {codigo} anulada correctamente.")
            self._cargar_lista()
        else:
            msg = r[1] if isinstance(r, tuple) and len(r) > 1 else "No se pudo anular la factura."
            messagebox.showerror("Caja" if "caja" in str(r).lower() else "Error", msg)

    def _abrir_cambiar_productos(self, factura_id, codigo):
        """Ventana para modificar los productos: permitido en facturas pagadas o pendientes de pago (en pendientes solo para cambio de producto)."""
        factura = self.modelo_facturas.obtener_por_id(factura_id)
        if not factura:
            messagebox.showerror("Factura", "No se encontró la factura.")
            return
        estado_low = str(factura[5]).lower() if factura[5] else ""
        if estado_low == "anulada":
            messagebox.showwarning(
                "Factura",
                "No se pueden modificar facturas anuladas.\n\n"
                "Las modificaciones están permitidas en facturas pagadas o en facturas pendientes de pago "
                "(en pendientes solo para cambio de producto; por ejemplo: producto dañado, el cliente devuelve lo dañado y se le cambia)."
            )
            return
        from datetime import date
        f_fecha = factura[3]
        if f_fecha is not None:
            hoy = date.today()
            fecha_factura = f_fecha.date() if hasattr(f_fecha, "date") else (f_fecha if isinstance(f_fecha, date) else date.fromisoformat(str(f_fecha)[:10]))
            if fecha_factura == hoy:
                from Modulo.Caja import puede_operar_caja
                ok, msg = puede_operar_caja()
                if not ok:
                    messagebox.showerror("Caja", msg)
                    return
        cliente_id = factura[2]
        lineas = self.modelo_ventas.listar_por_factura(factura_id)
        win = tk.Toplevel(self)
        win.title(f"Cambiar productos - {codigo}")
        win.geometry("620x560")
        win.minsize(560, 520)
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg=self.COL_CARD)
        f = tk.Frame(win, bg=self.COL_CARD, padx=20, pady=20)
        f.pack(fill="both", expand=True)
        tk.Label(f, text=f"Factura: {codigo} - Modificar productos del pedido", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 4))
        if estado_low == "pendiente":
            tk.Label(f, text="En facturas pendientes de pago use esta opción solo para cambio de producto (ej.: producto dañado, el cliente devuelve y se le reemplaza).",
                     bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9), wraplength=520).pack(anchor="w", pady=(0, 10))
        else:
            tk.Label(f, text="Modifique las líneas del pedido y guarde los cambios.", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 10))
        carrito = []  # [(producto_id, marca, cantidad, precio_unit)]
        frame_tabla = tk.Frame(f, bg=self.COL_CARD)
        frame_tabla.pack(fill="both", expand=True)
        cols = ("marca", "cantidad", "precio_unit", "subtotal")
        tree = ttk.Treeview(frame_tabla, columns=cols, show="headings", height=8)
        scroll = ttk.Scrollbar(frame_tabla, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        for c in cols:
            tree.heading(c, text=c.replace("_", " ").title())
            tree.column(c, width=100)
        def actualizar_tree():
            for i in tree.get_children():
                tree.delete(i)
            for (pid, marca, cant, precio) in carrito:
                st = round(precio * cant, 2)
                tree.insert("", "end", values=(marca, cant, precio, st))
        for (venta_id, producto_id, marca, cantidad, total) in lineas:
            precio_unit = float(total) / cantidad if cantidad else 0
            carrito.append((producto_id, marca, cantidad, precio_unit))
        actualizar_tree()
        row_act = tk.Frame(f, bg=self.COL_CARD)
        row_act.pack(fill="x", pady=(12, 8))
        tk.Label(row_act, text="Producto:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(0, 8))
        var_cant = tk.StringVar(value="1")
        combo_productos = ttk.Combobox(row_act, width=30, state="readonly")
        combo_productos.pack(side="left", padx=(0, 8))
        productos_lista = self.modelo_productos.listar()
        combo_productos["values"] = [f"{r[0]} - {r[1]} (stock: {r[2]}, ${r[3]})" for r in productos_lista]
        if productos_lista:
            combo_productos.current(0)
        tk.Label(row_act, text="Cantidad:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(8, 4))
        tk.Entry(row_act, textvariable=var_cant, width=6).pack(side="left", padx=(0, 8))
        def quitar():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Cambiar productos", "Seleccione una línea para quitar.")
                return
            idx = tree.index(sel[0])
            if 0 <= idx < len(carrito):
                carrito.pop(idx)
                actualizar_tree()
        def agregar():
            idx = combo_productos.current()
            if idx < 0 or idx >= len(productos_lista):
                return
            r = productos_lista[idx]
            producto_id, marca, stock, precio = r[0], r[1], int(r[2]), float(r[3])
            try:
                cantidad = int(var_cant.get() or "1")
            except ValueError:
                cantidad = 1
            if cantidad < 1:
                return
            disp = self.modelo_ventas.stock_disponible(producto_id)
            if cantidad > disp:
                messagebox.showwarning("Stock", f"Stock disponible: {disp}.")
                return
            carrito.append((producto_id, marca, cantidad, precio))
            actualizar_tree()
        tk.Button(row_act, text="Quitar línea", command=quitar, bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 9), cursor="hand2").pack(side="left", padx=(0, 8))
        tk.Button(row_act, text="Añadir producto", command=agregar, bg=self.COL_BTN, fg="white", relief="flat", font=("Segoe UI", 9), cursor="hand2").pack(side="left")
        def guardar():
            if not carrito:
                messagebox.showwarning("Cambiar productos", "El pedido debe tener al menos un producto.")
                return
            lineas_nuevas = [(pid, cant) for (pid, marca, cant, precio) in carrito]
            resultado = self.modelo_ventas.modificar_factura(factura_id, cliente_id, lineas_nuevas)
            if resultado is not None:
                messagebox.showinfo("Factura", f"Factura {codigo} actualizada. Nuevo total: ${resultado:.2f}")
                win.destroy()
                self._cargar_lista()
            else:
                messagebox.showerror("Error", "No se pudo modificar la factura (revise stock).")
        tk.Button(f, text="Guardar cambios", command=guardar, bg=self.COL_BTN, fg="white", relief="flat", font=("Segoe UI", 10, "bold"), cursor="hand2").pack(fill="x", pady=(12, 8))
        tk.Button(f, text="Cancelar", command=win.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", cursor="hand2").pack(fill="x")

    def _abrir_devolucion_cambio(self, factura_id, codigo):
        """Ventana para registrar devolución parcial (devolver cantidades)."""
        factura = self.modelo_facturas.obtener_por_id(factura_id)
        if factura and len(factura) >= 4 and factura[3] is not None:
            from datetime import date
            f_fecha = factura[3]
            hoy = date.today()
            fecha_factura = f_fecha.date() if hasattr(f_fecha, "date") else (f_fecha if isinstance(f_fecha, date) else date.fromisoformat(str(f_fecha)[:10]))
            if fecha_factura == hoy:
                from Modulo.Caja import puede_operar_caja
                ok, msg = puede_operar_caja()
                if not ok:
                    messagebox.showerror("Caja", msg)
                    return
        lineas = self.modelo_ventas.listar_por_factura(factura_id)
        if not lineas:
            messagebox.showinfo("Factura", "Esta factura no tiene líneas.")
            return
        win = tk.Toplevel(self)
        win.title(f"Devolución / cambio - {codigo}")
        win.geometry("580x500")
        win.minsize(520, 460)
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg=self.COL_CARD)
        f = tk.Frame(win, bg=self.COL_CARD, padx=20, pady=20)
        f.pack(fill="both", expand=True)
        tk.Label(f, text=f"Factura: {codigo} - Indicar cantidades a devolver", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 12))
        frame_tabla = tk.Frame(f, bg=self.COL_CARD)
        frame_tabla.pack(fill="both", expand=True)
        cols = ("venta_id", "marca", "cantidad_vendida", "devolver")
        tree = ttk.Treeview(frame_tabla, columns=cols, show="headings", height=8)
        scroll = ttk.Scrollbar(frame_tabla, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        for c in cols:
            tree.heading(c, text=c.replace("_", " ").title())
            tree.column(c, width=100)
        vars_devolver = []
        for (venta_id, producto_id, marca, cantidad, total) in lineas:
            var = tk.StringVar(value="0")
            vars_devolver.append((venta_id, cantidad, var))
            tree.insert("", "end", values=(venta_id, marca, cantidad, "0"))
        def on_seleccion(event, tree=tree, vars_devolver=vars_devolver):
            sel = tree.selection()
            if not sel:
                return
            idx = tree.index(sel[0])
            if 0 <= idx < len(vars_devolver):
                venta_id, cant_max, var = vars_devolver[idx]
                entry_devolver.focus_set()
                entry_devolver.delete(0, "end")
                entry_devolver.insert(0, var.get())
        entry_devolver = tk.Entry(f, width=8)
        entry_devolver.pack(anchor="w", pady=(8, 0))
        tk.Label(f, text="Cantidad a devolver (edite y pulse Actualizar fila)", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        def actualizar_fila():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Devolución", "Seleccione una línea.")
                return
            idx = tree.index(sel[0])
            if idx < 0 or idx >= len(vars_devolver):
                return
            try:
                val = int(entry_devolver.get() or "0")
            except ValueError:
                val = 0
            venta_id, cant_max, var = vars_devolver[idx]
            val = max(0, min(val, cant_max))
            var.set(str(val))
            tree.set(sel[0], "devolver", str(val))
        tree.bind("<<TreeviewSelect>>", on_seleccion)
        tk.Button(f, text="Actualizar fila", command=actualizar_fila, bg=self.COL_BTN, fg="white", relief="flat", font=("Segoe UI", 9), cursor="hand2").pack(anchor="w", pady=(8, 12))
        def guardar():
            lineas_dev = []
            for (venta_id, cant_max, var) in vars_devolver:
                try:
                    q = int(var.get() or "0")
                except ValueError:
                    q = 0
                if q > 0:
                    q = min(q, cant_max)
                    lineas_dev.append((venta_id, q))
            if not lineas_dev:
                messagebox.showwarning("Devolución", "Indique al menos una cantidad a devolver.")
                return
            if self.modelo_ventas.devolucion_parcial(factura_id, lineas_dev):
                fecha_str = datetime.now().strftime("%Y-%m-%d %H:%M")
                obs_lineas = []
                for (venta_id, q) in lineas_dev:
                    for lin in lineas:
                        if lin[0] == venta_id:
                            obs_lineas.append(f"Devolución: {lin[2]}, cantidad {q}. Reembolso/cambio.")
                            break
                if obs_lineas:
                    self.modelo_facturas.agregar_observacion(factura_id, f"{fecha_str} - " + " ".join(obs_lineas))
                messagebox.showinfo("Devolución", "Devolución registrada. Stock actualizado. Observaciones actualizadas.")
                win.destroy()
                self._cargar_lista()
            else:
                messagebox.showerror("Error", "No se pudo registrar la devolución.")
        tk.Button(f, text="Registrar devolución", command=guardar, bg=self.COL_BTN, fg="white", relief="flat", font=("Segoe UI", 10, "bold"), cursor="hand2").pack(fill="x", pady=(4, 8))
        tk.Button(f, text="Cancelar", command=win.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", cursor="hand2").pack(fill="x")

    def _cargar_lista(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        first_id = None
        for r in self.modelo_facturas.listar():
            # listar devuelve (id, codigo, cliente, fecha, total, estado)
            # formatear fecha y total para mostrar
            row = list(r)
            if len(row) >= 5 and row[4] is not None:
                try:
                    row[4] = f"${float(row[4]):.2f}"
                except (TypeError, ValueError):
                    pass
            if len(row) >= 4 and row[3]:
                row[3] = str(row[3])[:19]
            iid = self.tree.insert("", "end", values=row)
            if first_id is None:
                first_id = iid
        if first_id:
            self.tree.selection_set(first_id)
            self.tree.focus(first_id)

    def _ver_detalle(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Factura", "Seleccione una factura de la lista para ver su detalle.")
            return
        item = self.tree.item(sel[0], "values")
        if len(item) < 2:
            messagebox.showwarning("Factura", "Datos incompletos. Actualice la lista.")
            return
        try:
            factura_id = int(item[0])
        except (ValueError, TypeError):
            messagebox.showerror("Factura", "ID de factura no válido.")
            return
        codigo = item[1]
        cliente_nombre = item[2] if len(item) > 2 else "—"
        fecha = item[3] if len(item) > 3 else ""
        total_str = item[4] if len(item) > 4 else "$0.00"
        estado = item[5] if len(item) > 5 else ""

        factura = self.modelo_facturas.obtener_por_id(factura_id)
        if not factura:
            messagebox.showerror("Factura", f"No se encontró la factura {codigo}.")
            return
        lineas = self.modelo_ventas.listar_por_factura(factura_id)
        metodo_pago = factura[6] if len(factura) > 6 else None
        comprobante_ruta = factura[7] if len(factura) > 7 else None
        observaciones = factura[8] if len(factura) > 8 else ""
        vendedor_id = factura[9] if len(factura) > 9 else None
        vendedor_nombres = factura[10] if len(factura) > 10 else ""
        vendedor_apellidos = factura[11] if len(factura) > 11 else ""
        vendedor_txt = f"{vendedor_nombres or ''} {vendedor_apellidos or ''}".strip() if (vendedor_id and (vendedor_nombres or vendedor_apellidos)) else (f"ID {vendedor_id}" if vendedor_id else "—")

        self._abrir_ventana_detalle(
            factura_id=factura_id,
            codigo=codigo,
            cliente_nombre=cliente_nombre,
            fecha=fecha,
            total_str=total_str,
            estado=estado,
            metodo_pago=metodo_pago,
            comprobante_ruta=comprobante_ruta,
            observaciones=observaciones,
            lineas=lineas,
            vendedor_txt=vendedor_txt,
            vendedor_id=vendedor_id,
        )

    def _abrir_ventana_detalle(self, factura_id, codigo, cliente_nombre, fecha, total_str, estado, metodo_pago, comprobante_ruta, observaciones, lineas, vendedor_txt="—", vendedor_id=None):
        win = tk.Toplevel(self)
        win.title(f"Detalle factura {codigo}")
        win.geometry("640x620")
        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.configure(bg=self.COL_CARD)

        f = tk.Frame(win, bg=self.COL_CARD, padx=20, pady=20)
        f.pack(fill="both", expand=True)

        tk.Label(f, text=f"Factura: {codigo}", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 4))
        tk.Label(f, text=f"Cliente: {cliente_nombre}", bg=self.COL_CARD, fg=self.COL_MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w")
        tk.Label(f, text=f"Vendedor: {vendedor_txt}" + (f" (ID: {vendedor_id})" if vendedor_id else ""), bg=self.COL_CARD, fg=self.COL_MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w")
        tk.Label(f, text=f"Fecha: {fecha}", bg=self.COL_CARD, fg=self.COL_MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w")
        tk.Label(f, text=f"Estado: {estado}", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        saldo = self.modelo_abonos.saldo_pendiente(factura_id)
        if saldo is not None and str(estado).lower() == "pendiente_pago":
            tk.Label(f, text=f"Saldo pendiente: ${saldo:.2f}", bg=self.COL_CARD, fg="#059669",
                     font=("Segoe UI", 10, "bold")).pack(anchor="w")
            abonos = self.modelo_abonos.listar_por_factura(factura_id)
            if abonos:
                tk.Label(f, text=f"Abonos aplicados: {len(abonos)}", bg=self.COL_CARD, fg=self.COL_MUTED,
                         font=("Segoe UI", 9)).pack(anchor="w")
        if metodo_pago:
            tk.Label(f, text=f"Método de pago: {metodo_pago}", bg=self.COL_CARD, fg=self.COL_MUTED,
                     font=("Segoe UI", 10)).pack(anchor="w")
        # Comprobante / voucher (solo para Transferencia o Tarjeta)
        frame_comp = tk.Frame(f, bg=self.COL_CARD)
        frame_comp.pack(anchor="w", pady=(0, 4))
        if metodo_pago and str(metodo_pago).lower() in ("transferencia", "tarjeta"):
            if comprobante_ruta:
                nombre_archivo = os.path.basename(comprobante_ruta) if comprobante_ruta else ""
                tk.Label(frame_comp, text=f"Comprobante adjunto: {nombre_archivo}", bg=self.COL_CARD, fg=self.COL_MUTED,
                         font=("Segoe UI", 9)).pack(side="left")
            else:
                def adjuntar():
                    self._elegir_comprobante_detalle(win, factura_id, codigo, metodo_pago, frame_comp)
                tk.Button(frame_comp, text="Adjuntar comprobante de pago" if str(metodo_pago).lower() == "transferencia" else "Adjuntar voucher",
                          command=adjuntar, bg=self.COL_BTN, fg="white", relief="flat", font=("Segoe UI", 9), cursor="hand2").pack(side="left")

        tk.Label(f, text="Líneas del pedido", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(8, 4))
        frame_tabla = tk.Frame(f, bg=self.COL_CARD)
        frame_tabla.pack(fill="both", expand=True)
        cols_lin = ("marca", "cantidad", "precio_unit", "subtotal")
        tree_lin = ttk.Treeview(frame_tabla, columns=cols_lin, show="headings", height=5)
        scroll_lin = ttk.Scrollbar(frame_tabla, orient="vertical", command=tree_lin.yview)
        tree_lin.configure(yscrollcommand=scroll_lin.set)
        tree_lin.pack(side="left", fill="both", expand=True)
        scroll_lin.pack(side="right", fill="y")
        tree_lin.heading("marca", text="Producto")
        tree_lin.heading("cantidad", text="Cantidad")
        tree_lin.heading("precio_unit", text="Precio unit.")
        tree_lin.heading("subtotal", text="Subtotal")
        for c in cols_lin:
            tree_lin.column(c, width=110)
        tree_lin.column("marca", width=180)
        total_num = 0.0
        for lin in lineas:
            marca = lin[2]
            cantidad = int(lin[3])
            total_linea = float(lin[4]) if lin[4] is not None else 0.0
            total_num += total_linea
            precio_unit = total_linea / cantidad if cantidad else 0.0
            tree_lin.insert("", "end", values=(
                marca, cantidad, f"${precio_unit:.2f}", f"${total_linea:.2f}"
            ))
        # Subtotal (base imponible), IVA 15%, Total (total en BD se asume IVA incluido)
        subtotal_base = total_num / 1.15
        iva_monto = total_num - subtotal_base
        frame_totales = tk.Frame(f, bg=self.COL_CARD)
        frame_totales.pack(anchor="e", pady=(8, 4))
        tk.Label(frame_totales, text=f"Subtotal (base imponible): ${subtotal_base:.2f}", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 10)).pack(anchor="e")
        tk.Label(frame_totales, text=f"IVA (15%): ${iva_monto:.2f}", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 10)).pack(anchor="e")
        tk.Label(frame_totales, text=f"Total: ${total_num:.2f}", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="e")

        # Observaciones (devoluciones, cambios, notas)
        tk.Label(f, text="Observaciones (devoluciones, cambios, notas)", bg=self.COL_CARD, fg=self.COL_TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(12, 4))
        txt_observaciones = tk.Text(f, height=3, width=60, font=("Segoe UI", 10), wrap="word")
        txt_observaciones.pack(fill="x", pady=(0, 4))
        txt_observaciones.insert("1.0", observaciones or "")
        def guardar_observaciones():
            texto = txt_observaciones.get("1.0", "end").strip()
            if self.modelo_facturas.actualizar_observaciones(factura_id, texto):
                messagebox.showinfo("Observaciones", "Observaciones guardadas.")
            else:
                messagebox.showerror("Error", "No se pudo guardar.")
        tk.Button(f, text="Guardar observaciones", command=guardar_observaciones, bg=self.COL_BTN, fg="white",
                  relief="flat", font=("Segoe UI", 9), cursor="hand2").pack(anchor="w", pady=(0, 8))

        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat",
                     "font": ("Segoe UI", 10, "bold"), "cursor": "hand2"}
        row_btn = tk.Frame(f, bg=self.COL_CARD)
        row_btn.pack(fill="x", pady=(12, 0))

        def marcar_pagada():
            from Modulo.Caja import puede_operar_caja
            ok_caja, msg_caja = puede_operar_caja()
            if not ok_caja:
                messagebox.showerror("Caja", msg_caja)
                return
            sub = tk.Toplevel(win)
            sub.title("Marcar como pagada")
            sub.geometry("420x300")
            sub.transient(win)
            sub.grab_set()
            sub.configure(bg=self.COL_CARD)
            sf = tk.Frame(sub, bg=self.COL_CARD, padx=20, pady=20)
            sf.pack(fill="both", expand=True)
            tk.Label(sf, text="Método de pago:", bg=self.COL_CARD, fg=self.COL_TEXT, font=("Segoe UI", 10)).pack(anchor="w")
            var_metodo = tk.StringVar(value="Efectivo")
            ttk.Combobox(sf, textvariable=var_metodo, values=["Efectivo", "Tarjeta", "Transferencia", "Otro"],
                         state="readonly", width=24).pack(fill="x", pady=4)
            tk.Label(sf, text="Transferencia: adjunte comprobante de pago. Tarjeta: adjunte voucher.",
                     bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(10, 4))
            var_ruta_comprobante = [None]
            lbl_archivo = tk.Label(sf, text="Ningún archivo seleccionado.", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9))
            lbl_archivo.pack(anchor="w")
            def pedir_archivo():
                ruta = filedialog.askopenfilename(title="Seleccionar archivo", filetypes=[
                    ("Todos", "*.*"), ("PDF", "*.pdf"), ("Imágenes", "*.png *.jpg *.jpeg")])
                if ruta:
                    var_ruta_comprobante[0] = ruta
                    lbl_archivo.config(text=f"Archivo: {os.path.basename(ruta)}")
            tk.Button(sf, text="Seleccionar comprobante / voucher", command=pedir_archivo, **btn_style).pack(anchor="w", pady=(4, 12))
            def ok():
                metodo = var_metodo.get()
                if metodo and metodo.lower() in ("transferencia", "tarjeta") and not var_ruta_comprobante[0]:
                    messagebox.showwarning("Validación", "Para Transferencia debe adjuntar el comprobante de pago.\nPara Tarjeta debe adjuntar el voucher.")
                    return
                comprobante_ruta = None
                if var_ruta_comprobante[0] and metodo and metodo.lower() in ("transferencia", "tarjeta"):
                    comprobante_ruta = self._guardar_comprobante_archivo(factura_id, codigo, var_ruta_comprobante[0], metodo.lower() == "transferencia")
                r = self.modelo_facturas.marcar_pagada(factura_id, metodo, comprobante_ruta, getattr(self, "usuario_id", None))
                if r is True:
                    messagebox.showinfo("Pago", f"Factura {codigo} marcada como pagada.")
                    sub.destroy()
                    win.destroy()
                    self._cargar_lista()
                else:
                    msg = r[1] if isinstance(r, tuple) and len(r) > 1 else "No se pudo actualizar el estado."
                    messagebox.showerror("Pago", msg)
            tk.Button(sf, text="Marcar como pagado", command=ok, **btn_style).pack(fill="x", pady=(4, 6))
            tk.Button(sf, text="Cancelar", command=sub.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT,
                      relief="flat", cursor="hand2").pack(fill="x")

        if estado and str(estado).lower() in ("pendiente", "pendiente_pago"):
            tk.Button(row_btn, text="Marcar como pagada", command=marcar_pagada, **btn_style).pack(side="left", padx=(0, 8))
        if self.rol_actual and str(self.rol_actual).lower() == "administrador" and estado and str(estado).lower() not in ("anulada",):
            tk.Button(row_btn, text="Acciones (cambiar / devolución / eliminar)", command=lambda: self._mostrar_dialogo_acciones(factura_id, codigo, estado, cerrar_detalle=win.destroy),
                      bg=self.COL_BTN, fg="white", relief="flat", font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side="left", padx=(0, 8))
        tk.Button(row_btn, text="Cerrar", command=win.destroy, bg=self.COL_PANEL, fg=self.COL_TEXT,
                  relief="flat", font=("Segoe UI", 10), cursor="hand2").pack(side="left")

    def _elegir_comprobante_detalle(self, win, factura_id, codigo, metodo_pago, frame_comp):
        """Abre diálogo para adjuntar comprobante/voucher y actualiza la factura y el frame."""
        es_transferencia = str(metodo_pago).lower() == "transferencia"
        titulo = "Seleccionar comprobante de pago" if es_transferencia else "Seleccionar voucher"
        ruta_origen = filedialog.askopenfilename(title=titulo, filetypes=[
            ("Todos", "*.*"), ("PDF", "*.pdf"), ("Imágenes", "*.png *.jpg *.jpeg"),
        ])
        if not ruta_origen:
            return
        ruta_guardada = self._guardar_comprobante_archivo(factura_id, codigo, ruta_origen, es_transferencia)
        if not ruta_guardada:
            messagebox.showerror("Error", "No se pudo guardar el archivo.")
            return
        if self.modelo_facturas.guardar_comprobante(factura_id, ruta_guardada):
            messagebox.showinfo("Comprobante", "Archivo adjuntado correctamente.")
            for w in frame_comp.winfo_children():
                w.destroy()
            nombre = os.path.basename(ruta_guardada)
            tk.Label(frame_comp, text=f"Comprobante adjunto: {nombre}", bg=self.COL_CARD, fg=self.COL_MUTED,
                     font=("Segoe UI", 9)).pack(side="left")
        else:
            messagebox.showerror("Error", "No se pudo registrar el comprobante en la base de datos.")

    def _guardar_comprobante_archivo(self, factura_id, codigo, ruta_origen, es_transferencia):
        """Copia el archivo a comprobantes/ con nombre FAC-AAAA-NNNN_comprobante.ext o _voucher.ext. Devuelve ruta relativa."""
        os.makedirs(CARPETA_COMPROBANTES, exist_ok=True)
        ext = os.path.splitext(ruta_origen)[1] or ".pdf"
        sufijo = "comprobante" if es_transferencia else "voucher"
        nombre_destino = f"{codigo}_{sufijo}{ext}"
        ruta_destino = os.path.join(CARPETA_COMPROBANTES, nombre_destino)
        try:
            shutil.copy2(ruta_origen, ruta_destino)
            return ruta_destino
        except Exception:
            return None
