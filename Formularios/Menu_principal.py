import os
import tkinter as tk
from tkinter import ttk, messagebox
import importlib
import Util.generico as utl
from Util.paleta import PALETA_VITA
from Modulo.Reportes import Reportes

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except:
    PIL_AVAILABLE = False


class MainMenu(tk.Toplevel):
    def __init__(self, parent, nombres, apellidos, rol, icons_dir="assets/icons", usuario_id=None):
        super().__init__(parent)

        self.parent = parent
        try:
            # Solo hacer transient y grab si el parent está visible
            if parent.winfo_viewable():
                self.transient(parent)
                self.grab_set()
        except:
            pass
        self.protocol("WM_DELETE_WINDOW", self.cerrar)

        self.ANCHO = 1100
        self.ALTO = 650
        self.title("VITA MANAGER - Sistema de Gestión")
        self.minsize(800, 500)
        self.geometry(f"{self.ANCHO}x{self.ALTO}")
        self.resizable(True, True)

        # 🎨 Paleta
        p = PALETA_VITA
        self.COL_BG = p.get("COL_BG", "#fdf2f8")
        self.COL_PANEL = p.get("COL_PANEL", "#fce7f3")
        self.COL_HEADER = p.get("COL_HEADER", "#5eead4")
        self.COL_SIDEBAR = p.get("COL_SIDEBAR", "#f9a8d4")
        self.COL_CARD = p.get("COL_CARD", "#ffffff")
        self.COL_TEXT = p.get("COL_TEXT", "#1e293b")
        self.COL_MUTED = p.get("COL_MUTED", "#64748b")
        self.COL_ACCENT = p.get("COL_ACCENT", "#a855f7")
        self.COL_BTN = p.get("COL_BTN", "#6366f1")
        self.COL_BTN_HOVER = p.get("COL_BTN_HOVER", "#4f46e5")

        self.configure(bg=self.COL_BG)

        self.usuario = f"{nombres} {apellidos}".strip()
        self.usuario_id = usuario_id
        self.usuario_nombres = nombres or ""
        self.usuario_apellidos = apellidos or ""

        # 🔥 Normalizar rol por prefijo
        rol = rol.lower().strip()
        if rol.startswith("administrador"):
            self.rol = "administrador"
        elif rol.startswith("vendedor"):
            self.rol = "vendedor"
        elif rol.startswith("bodega"):
            self.rol = "bodega"
        else:
            self.rol = rol

        self.icons_dir = icons_dir
        self.sidebar_colapsado = False
        try:
            from Util.config_app import get_sidebar_ancho, get_sidebar_ancho_colapsado
            self.sidebar_ancho_expandido = get_sidebar_ancho()
            self.sidebar_ancho_colapsado = get_sidebar_ancho_colapsado()
        except Exception:
            self.sidebar_ancho_expandido = 190
            self.sidebar_ancho_colapsado = 50

        self.module_routes = {
            "Productos": ("Formularios.formulario_productos", "ProductosView"),
            "Clientes": ("Formularios.formulario_clientes", "ClientesView"),
            "Usuarios": ("Formularios.formulario_usuarios", "UsuariosView"),
            "Ventas": ("Formularios.formulario_ventas", "VentasView"),
            "Facturas": ("Formularios.formulario_facturas", "FacturasView"),
            "Caja": ("Formularios.formulario_caja", "CajaView"),
            "Reportes": ("Formularios.formulario_reportes", "ReportesView"),
            "Inventario": ("Formularios.formulario_inventario", "InventarioView"),
            "Config.": ("Formularios.formulario_config", "ConfigView"),
        }

        # Administrador: acceso total. Vendedor: sin Usuarios, no agrega productos; todos generan reportes. Bodega: Inventario + Reportes.
        self.permisos = {
            "administrador": ["Inicio", "Usuarios", "Clientes", "Productos", "Ventas", "Facturas", "Caja", "Reportes", "Inventario", "Config."],
            "vendedor": ["Inicio", "Clientes", "Productos", "Ventas", "Facturas", "Caja", "Reportes"],
            "bodega": ["Inicio", "Inventario", "Reportes"]
        }
        self.notificaciones = []  # Avisos (ej. stock en cero) que se muestran en Inicio

        self._setup_style()
        self._build_layout()
        self._build_header()
        self._build_sidebar()
        self._build_content()

        self.show_view("Inicio")
        utl.centrar_ventana(self, self.ALTO, self.ANCHO)
        try:
            self.state("zoomed")
        except Exception:
            pass

    # -------------------------
    def cerrar(self):
        self.grab_release()
        try:
            if self.parent.winfo_exists():
                self.parent.deiconify()
        except:
            pass
        self.destroy()
        try:
            if self.parent.winfo_exists():
                self.parent.destroy()
        except:
            pass

    # -------------------------
    def _setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except:
            pass
        style.configure("TFrame", background=self.COL_BG)
        style.configure("Header.TFrame", background=self.COL_PANEL)
        style.configure("Sidebar.TFrame", background=self.COL_SIDEBAR)
        style.configure("Content.TFrame", background=self.COL_BG)
        style.configure("Title.TLabel", background=self.COL_PANEL, foreground=self.COL_TEXT,
                        font=("Segoe UI", 14, "bold"))
        style.configure("Info.TLabel", background=self.COL_PANEL, foreground=self.COL_MUTED,
                        font=("Segoe UI", 10))

    # -------------------------
    def _build_layout(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.header = ttk.Frame(self, style="Header.TFrame", padding=(16, 10))
        self.header.grid(row=0, column=0, sticky="nsew")

        self.body = ttk.Frame(self)
        self.body.grid(row=1, column=0, sticky="nsew")
        self.body.grid_rowconfigure(0, weight=1)
        # Sidebar colapsable: ancho fijo mediante contenedor
        self.body.grid_columnconfigure(0, minsize=self.sidebar_ancho_expandido, weight=0)
        self.body.grid_columnconfigure(1, weight=1)

        self.sidebar_container = tk.Frame(self.body, width=self.sidebar_ancho_expandido, bg=self.COL_SIDEBAR)
        self.sidebar_container.grid(row=0, column=0, sticky="ns")
        self.sidebar_container.pack_propagate(False)  # Fuerza ancho fijo (el hijo usa pack)

        self.sidebar = ttk.Frame(self.sidebar_container, style="Sidebar.TFrame", padding=8)
        self.sidebar.pack(fill="both", expand=True)

        self.content = tk.Frame(self.body, bg=self.COL_BG)
        self.content.grid(row=0, column=1, sticky="nsew")

    # -------------------------
    def _build_header(self):
        self.header.grid_columnconfigure(0, weight=1)

        ttk.Label(self.header, text="VITA MANAGER", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(self.header,
                  text=f"Usuario: {self.usuario}  |  Rol: {self.rol.capitalize()}",
                  style="Info.TLabel").grid(row=1, column=0, sticky="w")

        tk.Button(self.header, text="Cerrar sesión", command=self.cerrar,
                  bg=self.COL_ACCENT, fg="white", relief="flat",
                  padx=14, pady=8, font=("Segoe UI", 10, "bold")).grid(row=0, column=1, rowspan=2)

    # -------------------------
    def _toggle_sidebar(self):
        """Colapsa o expande el menú lateral (slider)."""
        self.sidebar_colapsado = not self.sidebar_colapsado
        ancho = self.sidebar_ancho_colapsado if self.sidebar_colapsado else self.sidebar_ancho_expandido
        self.body.grid_columnconfigure(0, minsize=ancho, weight=0)
        if hasattr(self, "sidebar_container") and self.sidebar_container.winfo_exists():
            self.sidebar_container.configure(width=ancho)
        if hasattr(self, "_menu_label") and self._menu_label.winfo_exists():
            self._menu_label.config(text="" if self.sidebar_colapsado else "Menú Principal")
        if hasattr(self, "_logo_label") and self._logo_label and self._logo_label.winfo_exists():
            if self.sidebar_colapsado:
                self._logo_label.pack_forget()
            else:
                self._logo_label.pack(side="left", padx=(0, 6))
        if hasattr(self, "_toggle_btn") and self._toggle_btn.winfo_exists():
            self._toggle_btn.config(text="▶" if self.sidebar_colapsado else "◀")
        if hasattr(self, "_sidebar_foot") and self._sidebar_foot.winfo_exists():
            self._sidebar_foot.config(text="VITA" if self.sidebar_colapsado else "© VITA MANAGER | v1.0")
        for entry in getattr(self, "_menu_buttons_data", []):
            btn, full_text, short_text = entry
            if btn.winfo_exists():
                btn.config(text=short_text if self.sidebar_colapsado else full_text)

    def aplicar_ancho_sidebar(self, ancho_expandido=None, ancho_colapsado=None):
        """Aplica nuevos anchos del sidebar al instante (sin reiniciar)."""
        from Util.config_app import get_sidebar_ancho, get_sidebar_ancho_colapsado, set_sidebar_ancho, set_sidebar_ancho_colapsado
        if ancho_expandido is not None:
            ancho_expandido = max(80, min(350, int(ancho_expandido)))
            set_sidebar_ancho(ancho_expandido)
            self.sidebar_ancho_expandido = ancho_expandido
        if ancho_colapsado is not None:
            ancho_colapsado = max(40, min(150, int(ancho_colapsado)))
            set_sidebar_ancho_colapsado(ancho_colapsado)
            self.sidebar_ancho_colapsado = ancho_colapsado
        ancho_actual = self.sidebar_ancho_colapsado if self.sidebar_colapsado else self.sidebar_ancho_expandido
        self.body.grid_columnconfigure(0, minsize=ancho_actual, weight=0)
        if hasattr(self, "sidebar_container") and self.sidebar_container.winfo_exists():
            self.sidebar_container.configure(width=ancho_actual)
        self.update_idletasks()

    def _build_sidebar(self):
        logo_frame = ttk.Frame(self.sidebar, style="Sidebar.TFrame")
        logo_frame.pack(fill="x", pady=(0, 12))

        # Botón retraer primero (siempre visible) | Logo | Menú Principal
        self._toggle_btn = tk.Button(
            logo_frame, text="◀", command=self._toggle_sidebar,
            bg=self.COL_SIDEBAR, fg=self.COL_TEXT, relief="flat", font=("Segoe UI", 11, "bold"),
            cursor="hand2", padx=6, pady=4, bd=0, highlightthickness=0
        )
        self._toggle_btn.pack(side="left")
        # Icono VITA (se oculta al retraer)
        self._logo_icon = None
        self._logo_label = None
        icon_path = os.path.join("Imagenes", "icono_vita.png")
        if PIL_AVAILABLE and os.path.isfile(icon_path):
            try:
                img = Image.open(icon_path).resize((32, 32), Image.Resampling.LANCZOS)
                self._logo_icon = ImageTk.PhotoImage(img)
                self._logo_label = tk.Label(logo_frame, image=self._logo_icon, bg=self.COL_SIDEBAR)
                self._logo_label.pack(side="left", padx=(0, 6))
            except Exception:
                pass
        self._menu_label = tk.Label(
            logo_frame,
            text="Menú Principal",
            foreground=self.COL_TEXT,
            background=self.COL_SIDEBAR,
            font=("Segoe UI", 11, "bold")
        )
        self._menu_label.pack(side="left", padx=2)

        self.menu_buttons = []
        self._menu_buttons_data = []
        items = [
            ("Inicio", "home.png", "🏠"),
            ("Usuarios", "users.png", "👤"),
            ("Clientes", "clients.png", "🧾"),
            ("Productos", "products.png", "📦"),
            ("Ventas", "sales.png", "💳"),
            ("Facturas", "sales.png", "📄"),
            ("Caja", "sales.png", "💰"),
            ("Reportes", "reports.png", "📊"),
            ("Inventario", "products.png", "📥"),
            ("Config.", "settings.png", "⚙️"),
        ]

        # Contenedor: zona deslizable + pie de página fijo siempre visible
        sidebar_wrapper = tk.Frame(self.sidebar, bg=self.COL_SIDEBAR)
        sidebar_wrapper.pack(fill="both", expand=True)
        sidebar_wrapper.grid_rowconfigure(0, weight=1)
        sidebar_wrapper.grid_columnconfigure(0, weight=1)

        # Pie de página fijo abajo (siempre visible)
        foot_frame = tk.Frame(sidebar_wrapper, bg=self.COL_SIDEBAR)
        foot_frame.grid(row=1, column=0, sticky="ew")
        foot_frame.grid_columnconfigure(0, weight=1)
        self._sidebar_foot = tk.Label(
            foot_frame,
            text="© VITA MANAGER | v1.0",
            bg=self.COL_SIDEBAR,
            fg=self.COL_MUTED,
            font=("Segoe UI", 9)
        )
        self._sidebar_foot.pack(pady=(8, 4))

        # Área deslizable para los botones del menú (scroll con rueda, sin barra visible)
        canvas_container = tk.Frame(sidebar_wrapper, bg=self.COL_SIDEBAR)
        canvas_container.grid(row=0, column=0, sticky="nsew")
        canvas_container.grid_rowconfigure(0, weight=1)
        canvas_container.grid_columnconfigure(0, weight=1)
        self._sidebar_canvas = tk.Canvas(canvas_container, bg=self.COL_SIDEBAR, highlightthickness=0)
        scrollbar_sidebar = ttk.Scrollbar(canvas_container, orient="vertical", command=self._sidebar_canvas.yview)
        self._sidebar_canvas.configure(yscrollcommand=scrollbar_sidebar.set)
        scrollbar_sidebar.grid_remove()  # Oculto: scroll solo con rueda del ratón
        self._sidebar_canvas.grid(row=0, column=0, sticky="nsew")
        sidebar_inner = tk.Frame(self._sidebar_canvas, bg=self.COL_SIDEBAR)
        self._sidebar_inner_id = self._sidebar_canvas.create_window(0, 0, window=sidebar_inner, anchor="nw")

        def _on_sidebar_configure(event):
            self._sidebar_canvas.itemconfig(self._sidebar_inner_id, width=event.width)
            self._sidebar_canvas.configure(scrollregion=self._sidebar_canvas.bbox("all"))

        def _on_sidebar_inner_configure(event):
            self._sidebar_canvas.configure(scrollregion=self._sidebar_canvas.bbox("all"))

        def _on_mousewheel(event):
            self._sidebar_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        self._sidebar_canvas.bind("<Configure>", _on_sidebar_configure)
        sidebar_inner.bind("<Configure>", _on_sidebar_inner_configure)
        self._sidebar_canvas.bind("<Enter>", lambda e: self._sidebar_canvas.bind_all("<MouseWheel>", _on_mousewheel))
        self._sidebar_canvas.bind("<Leave>", lambda e: self._sidebar_canvas.unbind_all("<MouseWheel>"))

        for name, icon_file, fallback_emoji in items:
            if name not in self.permisos.get(self.rol, []):
                continue
            full_text = f"{fallback_emoji}  {name}"
            short_text = fallback_emoji  # Solo icono al retraer
            btn, has_image = self._sidebar_button(
                text=name,
                icon_file=icon_file,
                fallback=fallback_emoji,
                command=lambda n=name: self.show_view(n),
                parent=sidebar_inner
            )
            btn.pack(fill="x", pady=5)
            self.menu_buttons.append(btn)
            display_collapsed = "" if has_image else short_text  # Solo icono o emoji
            self._menu_buttons_data.append((btn, full_text, display_collapsed))

        ttk.Separator(sidebar_inner, orient="horizontal").pack(fill="x", pady=14)

    def _sidebar_button(self, text, icon_file, fallback, command, parent=None):
        """Crea un botón del sidebar: intenta cargar icono o usa emoji como respaldo.
        Devuelve (btn, has_image) para que el toggle sepa si mostrar solo icono o emoji al retraer."""
        contenedor = parent if parent is not None else self.sidebar
        label_text = f"{fallback}  {text}"
        btn_style = {"command": command, "bg": self.COL_BTN, "fg": "white", "relief": "flat",
                     "font": ("Segoe UI", 10, "bold"), "anchor": "w", "padx": 10, "pady": 8, "cursor": "hand2"}
        if PIL_AVAILABLE and self.icons_dir:
            path = os.path.join(self.icons_dir, icon_file)
            if os.path.isfile(path):
                try:
                    img = Image.open(path).resize((22, 22), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    btn = tk.Button(
                        contenedor, image=photo, text=f"  {text}",
                        compound="left", **btn_style
                    )
                    btn.image = photo
                    return (btn, True)
                except Exception:
                    pass
        btn = tk.Button(contenedor, text=label_text, **btn_style)
        return (btn, False)

    # -------------------------
    def _build_content(self):
        self.view_container = ttk.Frame(self.content, style="Content.TFrame")
        self.view_container.pack(fill="both", expand=True)

    # -------------------------
    def agregar_notificacion(self, mensaje):
        """Añade un aviso que se mostrará en la pantalla Inicio (ej. stock en cero)."""
        if mensaje and str(mensaje).strip():
            self.notificaciones.append(str(mensaje).strip())

    # -------------------------
    def _build_inicio(self):
        """Pantalla de inicio con resumen y estadísticas."""
        frame = tk.Frame(self.view_container, bg=self.COL_BG)
        frame.pack(fill="both", expand=True)

        # Título de bienvenida (color propio del header)
        header = tk.Frame(frame, bg=self.COL_HEADER, padx=24, pady=20)
        header.pack(fill="x")
        tk.Label(header, text=f"Bienvenido, {self.usuario}", font=("Segoe UI", 20, "bold"),
                 bg=self.COL_HEADER, fg=self.COL_TEXT).pack(anchor="w")
        tk.Label(header, text=f"Rol: {self.rol.capitalize()} · Resumen del sistema",
                 bg=self.COL_HEADER, fg=self.COL_MUTED, font=("Segoe UI", 11)).pack(anchor="w")

        # Avisos instantáneos (ej. stock en cero tras una venta)
        avisos = list(self.notificaciones)
        self.notificaciones.clear()
        if avisos:
            aviso_frame = tk.Frame(frame, bg="#fef3c7", padx=16, pady=12)
            aviso_frame.pack(fill="x", padx=24, pady=(0, 8))
            tk.Label(aviso_frame, text="⚠️ Avisos", font=("Segoe UI", 11, "bold"),
                     bg="#fef3c7", fg="#92400e").pack(anchor="w")
            for msg in avisos:
                tk.Label(aviso_frame, text=f"• {msg}", font=("Segoe UI", 10),
                         bg="#fef3c7", fg="#92400e", wraplength=700).pack(anchor="w", padx=(0, 0), pady=2)
            tk.Label(aviso_frame, text="Revise Inventario para reponer stock.", font=("Segoe UI", 9),
                     bg="#fef3c7", fg="#b45309").pack(anchor="w", pady=(4, 0))

        # Estadísticas (desde BD)
        try:
            repo = Reportes()
            stats = repo.estadisticas_dashboard()
        except Exception:
            stats = {"ventas_hoy": 0, "total_ventas_hoy": 0, "facturas_pendientes": 0,
                     "total_clientes": 0, "total_productos": 0, "productos_stock_bajo": 0,
                     "productos_agotados": [], "productos_proximos_agotarse": []}

        # --- Medidas de tarjetas (ajustar aquí según se necesite) ---
        ANCHO_TARJETA = 160
        ALTO_TARJETA = 140
        PADX_TARJETA = 10
        PADY_TARJETA = 8
        PADX_GRID = 10
        PADY_GRID = 10
        FONT_EMOJI = ("Segoe UI", 18)
        FONT_TITULO = ("Segoe UI", 9)
        FONT_VALOR = ("Segoe UI", 16, "bold")
        FONT_SUBTITULO = ("Segoe UI", 8)
        PADY_EMOJI = (0, 3)
        WRAP_TARJETA = ANCHO_TARJETA - PADX_TARJETA * 2
        # -----------------------------------------------------------

        body = tk.Frame(frame, bg=self.COL_BG, padx=24, pady=24)
        body.pack(fill="x", expand=False)
        for c in range(6):
            body.grid_columnconfigure(c, weight=1)
        body.grid_rowconfigure(0, weight=0)

        def _tarjeta(parent, fila, col, emoji, titulo, valor, subtitulo=None, card_bg=None, card_fg=None, border_color=None):
            bg = card_bg or self.COL_CARD
            fg = card_fg or self.COL_TEXT
            fg_muted = card_fg if card_fg else self.COL_MUTED
            border = border_color or self.COL_PANEL
            wrapper = tk.Frame(parent, bg=self.COL_BG)
            wrapper.grid(row=fila, column=col, sticky="nsew", padx=PADX_GRID, pady=PADY_GRID)
            wrapper.grid_columnconfigure(0, weight=1)
            card = tk.Frame(wrapper, bg=bg, width=ANCHO_TARJETA, height=ALTO_TARJETA,
                            padx=PADX_TARJETA, pady=PADY_TARJETA,
                            highlightthickness=1, highlightbackground=border)
            card.pack(anchor="n")
            card.pack_propagate(False)
            tk.Label(card, text=emoji, font=FONT_EMOJI, bg=bg, fg=fg).pack(anchor="w", pady=PADY_EMOJI)
            tk.Label(card, text=titulo, font=FONT_TITULO, bg=bg, fg=fg_muted,
                     wraplength=WRAP_TARJETA).pack(anchor="w")
            tk.Label(card, text=valor, font=FONT_VALOR, bg=bg, fg=fg).pack(anchor="w")
            if subtitulo:
                tk.Label(card, text=subtitulo, font=FONT_SUBTITULO, bg=bg, fg=fg_muted,
                         wraplength=WRAP_TARJETA).pack(anchor="w")

        _tarjeta(body, 0, 0, "📦", "Ventas hoy", str(stats["ventas_hoy"]), f"Total: ${stats['total_ventas_hoy']:.2f}")
        _tarjeta(body, 0, 1, "📄", "Facturas pendientes", str(stats["facturas_pendientes"]), "Por cobrar")
        _tarjeta(body, 0, 2, "👥", "Clientes", str(stats["total_clientes"]), "En el sistema")
        _tarjeta(body, 0, 3, "🛒", "Productos", str(stats["total_productos"]), "En catálogo")
        try:
            from Util.config_app import get_umbral_stock_bajo
            umbral_label = get_umbral_stock_bajo()
        except Exception:
            umbral_label = 50
        agotados = stats.get("productos_agotados") or []
        proximos = stats.get("productos_proximos_agotarse") or []
        if agotados:
            _tarjeta(body, 0, 4, "⚠️", f"Stock bajo (<{umbral_label})", str(stats["productos_stock_bajo"]),
                     "Revisar en Inventario", card_bg="#fecaca", card_fg="#991b1b", border_color="#dc2626")
        elif proximos:
            _tarjeta(body, 0, 4, "⚠️", f"Stock bajo (<{umbral_label})", str(stats["productos_stock_bajo"]),
                     "Revisar en Inventario", card_bg="#fef08a", card_fg="#854d0e", border_color="#eab308")
        else:
            _tarjeta(body, 0, 4, "⚠️", f"Stock bajo (<{umbral_label})", str(stats["productos_stock_bajo"]), "Revisar en Inventario")

        # Productos agotados o próximos a agotarse (lista visible)
        if agotados or proximos:
            fila_stock = tk.Frame(frame, bg=self.COL_BG)
            fila_stock.pack(fill="x", padx=24, pady=(8, 0))
            fila_stock.grid_columnconfigure(0, weight=1)
            card_stock = tk.Frame(fila_stock, bg="#fef3c7", padx=16, pady=12)
            card_stock.pack(fill="x")
            tk.Label(card_stock, text="⚠️ Productos agotados o próximos a agotarse",
                     font=("Segoe UI", 12, "bold"), bg="#fef3c7", fg="#92400e").pack(anchor="w")
            for item in agotados:
                id_p, marca, stock = (item[0], item[1], item[2]) if len(item) >= 3 else (0, item[0] if item else "", item[1] if len(item) > 1 else 0)
                desc = marca or "(sin descripción)"
                tk.Label(card_stock, text=f"• ID {id_p} — {desc} — Agotado (0)",
                         font=("Segoe UI", 10), bg="#fef3c7", fg="#b45309", wraplength=700).pack(anchor="w", padx=(0, 0), pady=1)
            for item in proximos:
                id_p, marca, stock = (item[0], item[1], item[2]) if len(item) >= 3 else (0, item[0] if item else "", item[1] if len(item) > 1 else 0)
                desc = marca or "(sin descripción)"
                tk.Label(card_stock, text=f"• ID {id_p} — {desc} — Quedan {stock} unidad(es)",
                         font=("Segoe UI", 10), bg="#fef3c7", fg="#92400e", wraplength=700).pack(anchor="w", padx=(0, 0), pady=1)
            tk.Label(card_stock, text="Revisar en Inventario para reponer.", font=("Segoe UI", 9),
                     bg="#fef3c7", fg="#b45309").pack(anchor="w", pady=(6, 0))
        elif stats.get("productos_stock_bajo", 0) == 0:
            # Ningún producto bajo: mensaje breve
            fila_ok = tk.Frame(frame, bg=self.COL_BG)
            fila_ok.pack(fill="x", padx=24, pady=(4, 0))
            tk.Label(fila_ok, text="✓ Sin productos agotados ni próximos a agotarse.",
                     font=("Segoe UI", 10), bg=self.COL_BG, fg=self.COL_MUTED).pack(anchor="w")

        wrapper_msg = tk.Frame(body, bg=self.COL_BG)
        wrapper_msg.grid(row=0, column=5, sticky="nsew", padx=PADX_GRID, pady=PADY_GRID)
        wrapper_msg.grid_columnconfigure(0, weight=1)
        msg_card = tk.Frame(wrapper_msg, bg=self.COL_CARD, width=ANCHO_TARJETA, height=ALTO_TARJETA,
                            padx=PADX_TARJETA, pady=PADY_TARJETA,
                            highlightthickness=1, highlightbackground=self.COL_PANEL)
        msg_card.pack(anchor="n")
        msg_card.pack_propagate(False)
        tk.Label(msg_card, text="💡", font=FONT_EMOJI, bg=self.COL_CARD).pack(anchor="w", pady=PADY_EMOJI)
        tk.Label(msg_card, text="Accesos rápidos", font=FONT_TITULO, bg=self.COL_CARD, fg=self.COL_TEXT).pack(anchor="w")
        tk.Label(msg_card, text="Ventas · Facturas · Reportes · Inventario", bg=self.COL_CARD, fg=self.COL_MUTED,
                 font=FONT_SUBTITULO, wraplength=WRAP_TARJETA).pack(anchor="w")

        # Gráfico de resumen (barras horizontales) — MEDIDAS para ajustar después:
        #   figsize: (ancho_pulgadas, alto_pulgadas) → (6, 2.2)
        #   font.size: 9
        #   chart_frame.pack pady: (0, 16)
        #   subplots_adjust (opcional, 0–1): left=0.15, right=0.95, top=0.92, bottom=0.15
        chart_frame = tk.Frame(frame, bg=self.COL_BG)
        chart_frame.pack(fill="both", expand=True, pady=(8, 16))
        try:
            import matplotlib
            matplotlib.use("TkAgg")
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            from matplotlib.figure import Figure
            from matplotlib import rcParams
            rcParams["font.size"] = 9
            fig = Figure(figsize=(6, 2.5), facecolor="#f0fdf4", dpi=90)
            fig.subplots_adjust(left=0.22, right=0.96, top=0.88, bottom=0.22)
            ax = fig.add_subplot(111)
            labels = ["Ventas hoy", "Fact. pend.", "Clientes", "Productos", "Stock bajo"]
            valores = [
                stats["ventas_hoy"],
                stats["facturas_pendientes"],
                stats["total_clientes"],
                stats["total_productos"],
                stats["productos_stock_bajo"],
            ]
            colores = ["#14b8a6", "#6366f1", "#8b5cf6", "#06b6d4", "#f59e0b"]
            y_pos = range(len(labels))
            bars = ax.barh(y_pos, valores, color=colores, height=0.5, edgecolor="white", linewidth=0.8)
            ax.set_yticks(y_pos)
            ax.set_yticklabels(labels)
            ax.set_xlabel("Cantidad", fontsize=10)
            ax.set_title("Resumen del sistema")
            ax.set_facecolor("#f0fdf4")
            fig.patch.set_facecolor("#f0fdf4")
            for spine in ax.spines.values():
                spine.set_visible(False)
            canvas = FigureCanvasTkAgg(fig, master=chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
            chart_frame._chart_canvas = canvas
        except Exception:
            tk.Label(chart_frame, text="(Gráfico no disponible: instale matplotlib para ver el resumen visual)",
                     bg=self.COL_BG, fg=self.COL_MUTED, font=("Segoe UI", 9)).pack(pady=8)

    # -------------------------
    def show_view(self, name):
        for w in self.view_container.winfo_children():
            w.destroy()

        if name == "Inicio":
            self._build_inicio()
            return

        # Abrir módulo dentro del contenedor
        self._open_module(name)

    # -------------------------
    def _open_module(self, name):
        if name not in self.permisos.get(self.rol, []):
            messagebox.showerror("Acceso denegado", "No tiene permiso.")
            return

        route = self.module_routes.get(name)
        if not route:
            return

        try:
            mod = importlib.import_module(route[0])
            ViewClass = getattr(mod, route[1])

            # ✅ Cargar módulo dentro del contenedor
            for w in self.view_container.winfo_children():
                w.destroy()

            palette = {
                "COL_BG": self.COL_BG,
                "COL_PANEL": self.COL_PANEL,
                "COL_CARD": self.COL_CARD,
                "COL_TEXT": self.COL_TEXT,
                "COL_MUTED": self.COL_MUTED,
                "COL_ACCENT": self.COL_ACCENT,
                "COL_BTN": self.COL_BTN
            }

            # El módulo se renderiza dentro del área central (Ventas/Reportes reciben datos del usuario)
            kwargs = {"rol_actual": self.rol, "palette": palette}
            if name == "Ventas" and self.usuario_id is not None:
                kwargs["vendedor_id"] = self.usuario_id
                kwargs["vendedor_nombres"] = self.usuario_nombres
                kwargs["vendedor_apellidos"] = self.usuario_apellidos
            if name == "Reportes":
                if self.usuario_id is not None:
                    kwargs["usuario_id"] = self.usuario_id
                kwargs["usuario_nombre"] = getattr(self, "usuario", "")
            if name == "Config.":
                kwargs["on_aplicar_sidebar"] = self.aplicar_ancho_sidebar
                if self.usuario_id is not None:
                    kwargs["usuario_id"] = self.usuario_id
                    kwargs["usuario_nombre"] = getattr(self, "usuario", "")
            if name == "Usuarios" and self.usuario_id is not None:
                kwargs["usuario_id"] = self.usuario_id
            if name == "Caja" and self.usuario_id is not None:
                kwargs["usuario_id"] = self.usuario_id
            if name == "Facturas" and self.usuario_id is not None:
                kwargs["usuario_id"] = self.usuario_id
            ViewClass(self.view_container, **kwargs)

        except Exception as e:
            messagebox.showerror("Error", str(e))