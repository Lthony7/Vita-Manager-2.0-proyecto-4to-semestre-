import json
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from Util.paleta import PALETA_TRACEFLOW
from Util.config_app import cargar, get_caja_horario, set_caja_horario, get_empresa, set_empresa, get_sidebar_ancho, get_sidebar_ancho_colapsado
from Conexion.conexion_bd import ConexionDB
from Util.schema_bd import col_cliente_factura


class ConfigView(tk.Frame):
    def __init__(self, parent, rol_actual=None, palette=None, usuario_id=None, usuario_nombre=None, on_aplicar_sidebar=None):
        super().__init__(parent)
        self.pack(fill="both", expand=True)
        self.rol_actual = (rol_actual or "").strip().lower()
        self.usuario_id = usuario_id
        self.usuario_nombre = usuario_nombre or ""
        self.on_aplicar_sidebar = on_aplicar_sidebar  # Callback para aplicar anchos al instante

        palette = palette or PALETA_TRACEFLOW
        self.COL_BG = palette.get("COL_BG", PALETA_TRACEFLOW["COL_BG"])
        self.COL_PANEL = palette.get("COL_PANEL", PALETA_TRACEFLOW["COL_PANEL"])
        self.COL_CARD = palette.get("COL_CARD", PALETA_TRACEFLOW["COL_CARD"])
        self.COL_TEXT = palette.get("COL_TEXT", PALETA_TRACEFLOW["COL_TEXT"])
        self.COL_MUTED = palette.get("COL_MUTED", PALETA_TRACEFLOW["COL_MUTED"])
        self.COL_BTN = palette.get("COL_BTN", PALETA_TRACEFLOW.get("COL_BTN", "#6366f1"))

        emp = get_empresa()
        self.var_empresa_nombre = tk.StringVar(value=emp.get("nombre", ""))
        self.var_empresa_ruc = tk.StringVar(value=emp.get("ruc", ""))
        self.var_empresa_direccion = tk.StringVar(value=emp.get("direccion", ""))
        self.var_empresa_telefono = tk.StringVar(value=emp.get("telefono", ""))
        self.var_empresa_email = tk.StringVar(value=emp.get("email", ""))
        hi, hf = get_caja_horario()
        self.var_caja_hora_inicio = tk.StringVar(value=hi)
        self.var_caja_hora_fin = tk.StringVar(value=hf)
        self.var_sidebar_expandido = tk.StringVar(value=str(get_sidebar_ancho()))
        self.var_sidebar_colapsado = tk.StringVar(value=str(get_sidebar_ancho_colapsado()))

        self._build_ui()

    def _build_ui(self):
        root = ttk.Frame(self)
        root.pack(fill="both", expand=True)
        root.grid_rowconfigure(1, weight=1)
        root.grid_columnconfigure(0, weight=1)

        header = tk.Frame(root, bg=self.COL_PANEL, padx=16, pady=12)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))

        tk.Label(header, text="Módulo: Configuración",
                 bg=self.COL_PANEL, fg=self.COL_TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(header, text="Datos del negocio, horario laboral, respaldos e información del sistema.",
                 bg=self.COL_PANEL, fg=self.COL_MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 0))

        body = tk.Frame(root, bg=self.COL_BG)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        # Contenedor con scroll vertical para ver todo el contenido
        canvas = tk.Canvas(body, bg=self.COL_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.grid(row=0, column=1, sticky="ns")
        canvas.grid(row=0, column=0, sticky="nsew")

        card = tk.Frame(canvas, bg=self.COL_CARD, padx=14, pady=14)
        self._card_id = canvas.create_window(0, 0, window=card, anchor="nw")

        def _on_canvas_configure(event):
            canvas.itemconfig(self._card_id, width=event.width)
        def _on_card_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind("<Configure>", _on_canvas_configure)
        card.bind("<Configure>", _on_card_configure)
        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _on_mousewheel))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat", "padx": 14, "pady": 10,
                     "cursor": "hand2", "font": ("Segoe UI", 10, "bold")}

        # --- Datos del negocio ---
        tk.Label(card, text="Datos del negocio", bg=self.COL_CARD, fg=self.COL_TEXT,
                font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 4))
        tk.Label(card, text="Información fiscal y de contacto para facturas y reportes.",
                 bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 8))
        self._campo(card, "Nombre o razón social:", self.var_empresa_nombre)
        self._campo(card, "RUC / NIT:", self.var_empresa_ruc)
        self._campo(card, "Dirección:", self.var_empresa_direccion)
        self._campo(card, "Teléfono:", self.var_empresa_telefono)
        self._campo(card, "Correo electrónico:", self.var_empresa_email)
        tk.Button(card, text="Guardar datos del negocio", command=self._guardar_empresa, **btn_style).pack(anchor="w", pady=(4, 16))

        # --- Horario laboral (caja) ---
        tk.Label(card, text="Horario laboral de caja", bg=self.COL_CARD, fg=self.COL_TEXT,
                font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(16, 4))
        tk.Label(card, text="Hora de inicio y cierre según el tipo de negocio (ej. oficina 08:00-17:00, centro comercial hasta 21:00).",
                 bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 6))
        f_horario = tk.Frame(card, bg=self.COL_CARD)
        f_horario.pack(fill="x", pady=(0, 4))
        tk.Label(f_horario, text="Hora inicio:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10), width=12, anchor="w").pack(side="left", padx=(0, 8))
        tk.Entry(f_horario, textvariable=self.var_caja_hora_inicio, font=("Segoe UI", 11), width=8).pack(side="left", padx=(0, 16))
        tk.Label(f_horario, text="Hora cierre:", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10), width=12, anchor="w").pack(side="left", padx=(0, 8))
        tk.Entry(f_horario, textvariable=self.var_caja_hora_fin, font=("Segoe UI", 11), width=8).pack(side="left", padx=(0, 8))
        tk.Button(f_horario, text="Guardar horario", command=self._guardar_horario_caja, **btn_style).pack(side="left", padx=(0, 8))
        f_presets = tk.Frame(card, bg=self.COL_CARD)
        f_presets.pack(fill="x", pady=(0, 14))
        tk.Button(f_presets, text="Normal (17:00)", command=lambda: self._aplicar_preset_horario("17:00"),
                  bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 9), cursor="hand2").pack(side="left", padx=(0, 8))
        tk.Button(f_presets, text="Centro comercial (21:00)", command=lambda: self._aplicar_preset_horario("21:00"),
                  bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 9), cursor="hand2").pack(side="left")

        # --- Ancho del sidebar (se aplica al instante) ---
        tk.Label(card, text="Ancho del sidebar", bg=self.COL_CARD, fg=self.COL_TEXT,
                font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(20, 4))
        tk.Label(card, text="Cambie los valores y pulse Aplicar para ver el cambio al instante (sin reiniciar).",
                 bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 6))
        f_sidebar = tk.Frame(card, bg=self.COL_CARD)
        f_sidebar.pack(fill="x", pady=(0, 4))
        tk.Label(f_sidebar, text="Expandido (px):", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10), width=14, anchor="w").pack(side="left", padx=(0, 8))
        tk.Spinbox(f_sidebar, from_=80, to=350, textvariable=self.var_sidebar_expandido, font=("Segoe UI", 10), width=6).pack(side="left", padx=(0, 16))
        tk.Label(f_sidebar, text="Retraído (px):", bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 10), width=14, anchor="w").pack(side="left", padx=(0, 8))
        tk.Spinbox(f_sidebar, from_=40, to=150, textvariable=self.var_sidebar_colapsado, font=("Segoe UI", 10), width=6).pack(side="left", padx=(0, 8))
        tk.Button(f_sidebar, text="Aplicar", command=self._aplicar_ancho_sidebar, **btn_style).pack(side="left", padx=(0, 8))
        tk.Label(card, text="Ej: 200 expandido, 50 retraído.",
                 bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 12))

        # --- Respaldar BD ---
        tk.Label(card, text="Exportar respaldo", bg=self.COL_CARD, fg=self.COL_TEXT,
                font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(20, 4))
        tk.Label(card, text="Exporta clientes, productos y facturas a un archivo JSON con fecha.",
                 bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 6))
        tk.Button(card, text="Exportar respaldo (JSON)", command=self._exportar_respaldo, **btn_style).pack(fill="x", pady=(0, 16))

        # --- Información del sistema ---
        tk.Label(card, text="Información del sistema", bg=self.COL_CARD, fg=self.COL_TEXT,
                font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 4))
        f_info = tk.Frame(card, bg=self.COL_CARD)
        f_info.pack(anchor="w", pady=(0, 4))
        self.lbl_info_sistema = tk.Label(f_info, text="", bg=self.COL_CARD, fg=self.COL_MUTED,
                                         font=("Segoe UI", 9), justify="left")
        self.lbl_info_sistema.pack(anchor="w")
        self._actualizar_info_sistema()

    def _campo(self, parent, label, variable):
        """Crea un par label + entry compacto."""
        tk.Label(parent, text=label, bg=self.COL_CARD, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 0))
        tk.Entry(parent, textvariable=variable, font=("Segoe UI", 11)).pack(fill="x", pady=(2, 4))

    def _actualizar_info_sistema(self):
        """Muestra versión y estado de la base de datos."""
        try:
            conn = ConexionDB.obtener_conexion()
            if conn:
                try:
                    cur = conn.cursor()
                    cur.execute("SELECT 1")
                    cur.close()
                finally:
                    conn.close()
                estado_bd = "Conectada"
            else:
                estado_bd = "Sin conexión"
        except Exception:
            estado_bd = "Error de conexión"
        txt = f"TraceFlow v1.0  |  Base de datos: {estado_bd}"
        if hasattr(self, "lbl_info_sistema"):
            self.lbl_info_sistema.config(text=txt)

    def _aplicar_ancho_sidebar(self):
        """Aplica anchos del sidebar al instante (llama callback del menú principal)."""
        try:
            exp = int(self.var_sidebar_expandido.get() or 190)
            col = int(self.var_sidebar_colapsado.get() or 50)
        except ValueError:
            messagebox.showwarning("Config.", "Valores numéricos (ej: 200, 50).")
            return
        if self.on_aplicar_sidebar:
            self.on_aplicar_sidebar(ancho_expandido=exp, ancho_colapsado=col)
            messagebox.showinfo("Config.", "Ancho del sidebar aplicado. Cambio visible al instante.")
        else:
            from Util.config_app import set_sidebar_ancho, set_sidebar_ancho_colapsado
            set_sidebar_ancho(exp)
            set_sidebar_ancho_colapsado(col)
            messagebox.showinfo("Config.", "Guardado. Reinicie la aplicación para ver el cambio.")

    def _guardar_empresa(self):
        set_empresa(
            self.var_empresa_nombre.get(),
            self.var_empresa_ruc.get(),
            self.var_empresa_direccion.get(),
            self.var_empresa_telefono.get(),
            self.var_empresa_email.get(),
        )
        messagebox.showinfo("Configuración", "Datos del negocio guardados correctamente.")

    def _aplicar_preset_horario(self, hora_fin):
        """Aplica preset de hora de cierre (ej. 17:00 o 21:00). Inicio 08:00."""
        self.var_caja_hora_inicio.set("08:00")
        self.var_caja_hora_fin.set(hora_fin)
        set_caja_horario("08:00", hora_fin)
        messagebox.showinfo("Config.", f"Horario de caja: 08:00 - {hora_fin}.")

    def _guardar_horario_caja(self):
        hi = (self.var_caja_hora_inicio.get() or "").strip()
        hf = (self.var_caja_hora_fin.get() or "").strip()
        if not hi or not hf:
            messagebox.showwarning("Config.", "Indique hora inicio y hora cierre (formato HH:MM).")
            return
        for part in hi.split(":") + hf.split(":"):
            try:
                int(part)
            except ValueError:
                messagebox.showwarning("Config.", "Use formato HH:MM (ej. 08:00, 17:00).")
                return
        set_caja_horario(hi, hf)
        messagebox.showinfo("Config.", "Horario de caja guardado.")

    def _exportar_respaldo(self):
        ruta = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("Todos", "*.*")],
            initialfile=f"respaldo_traceflow_{datetime.now().strftime('%Y%m%d_%H%M')}.json"
        )
        if not ruta:
            return
        conn = ConexionDB.obtener_conexion()
        if conn is None:
            messagebox.showerror("Respaldo", "No hay conexión a la base de datos.")
            return
        try:
            cursor = conn.cursor()
            out = {"fecha_export": datetime.now().isoformat(), "clientes": [], "productos": [], "facturas": []}

            cursor.execute("SELECT id_cliente, cedula, nombres, apellidos FROM vita_manager_bd.cliente ORDER BY id_cliente")
            for row in cursor.fetchall():
                out["clientes"].append({"id": row[0], "cedula": str(row[1]), "nombres": str(row[2]), "apellidos": str(row[3]) if row[3] else ""})

            cursor.execute("SELECT id_producto, marca, stock, precio FROM vita_manager_bd.producto ORDER BY id_producto")
            cols = ["id", "marca", "stock", "precio"]
            for row in cursor.fetchall():
                out["productos"].append(dict(zip(cols, [row[0], row[1], row[2], float(row[3])])))

            col = col_cliente_factura(cursor)
            cursor.execute(f"SELECT id_factura, codigo, {col}, fecha, total, estado FROM vita_manager_bd.factura ORDER BY id_factura")
            cols = ["id", "codigo", "id_cliente", "fecha", "total", "estado"]
            for row in cursor.fetchall():
                out["facturas"].append(dict(zip(cols, [row[0], row[1], row[2], row[3].isoformat() if hasattr(row[3], "isoformat") else str(row[3]), float(row[4]), row[5]])))

            cursor.close()
            conn.close()

            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Respaldo", f"Respaldo exportado correctamente a:\n{ruta}")
        except Exception as e:
            messagebox.showerror("Respaldo", f"Error al exportar:\n{e}")


if __name__ == '__main__':
    roo = tk.Tk()
    roo.title('Pruebas Configuración')
    roo.geometry('900x500')
    ConfigView(roo, palette=PALETA_TRACEFLOW)
    roo.mainloop()
