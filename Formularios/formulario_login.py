import tkinter as tk
from tkinter import ttk, messagebox
import Util.generico as utl
from Modulo.Login import Login
from Formularios.Menu_principal import MainMenu
from Util.paleta import PALETA_VITA


class FormLoginDesigner:

    def __init__(self):
        self.ventana = tk.Tk()

        # 🎨 Paleta de colores institucional
        self.COL_BG = PALETA_VITA.get("COL_BG", "#f0fdf4")
        self.COL_PANEL = PALETA_VITA.get("COL_PANEL", "#ffffff")
        self.COL_TEXT = PALETA_VITA.get("COL_TEXT", "#1e293b")
        self.COL_MUTED = PALETA_VITA.get("COL_MUTED", "#64748b")
        self.COL_ACCENT = PALETA_VITA.get("COL_ACCENT", "#00b4cc")

        self._configurar_ventana()
        self._crear_variables()
        self._crear_widgets()
        self._eventos()
        self.ventana.mainloop()

    def _configurar_ventana(self):
        self.ventana.title("VITA MANAGER - Inicio de sesión")
        self.ventana.config(bg=self.COL_BG)
        self.ventana.resizable(False, False)
        utl.centrar_ventana(self.ventana, 500, 800)  # Ajustado para visualización balanceada

        try:
            self.logo_icon = utl.leer_imagen("Imagenes/logo.png", (32, 32))
            self.ventana.iconphoto(False, self.logo_icon)
        except:
            pass

    def _crear_variables(self):
        self.usuario_var = tk.StringVar(value="Usuario")
        self.password_var = tk.StringVar(value="Contraseña")
        self._placeholder_usuario = "Usuario"
        self._placeholder_pass = "Contraseña"

    def _crear_widgets(self):
        frame_principal = tk.Frame(self.ventana, bg=self.COL_BG)
        frame_principal.pack(expand=True, fill="both")

        # --- Panel Izquierdo: Branding ---
        frame_logo = tk.Frame(frame_principal, bg=self.COL_BG, width=300)
        frame_logo.pack(side="left", fill="both", padx=20)

        try:
            logo = utl.leer_imagen("Imagenes/logo.png", (200, 200))
            label_logo = tk.Label(frame_logo, image=logo, bg=self.COL_BG)
            label_logo.image = logo
            label_logo.pack(expand=True, pady=(20, 0))
        except:
            tk.Label(frame_logo, text="VITA", font=("Arial", 40),
                     bg=self.COL_BG, fg=self.COL_ACCENT).pack(expand=True)

        tk.Label(frame_logo, text="VITA MANAGER", font=("Segoe UI", 20, "bold"),
                 fg=self.COL_ACCENT, bg=self.COL_BG).pack(pady=(0, 40))

        # --- Panel Derecho: Formulario ---
        frame_form = tk.Frame(frame_principal, bg=self.COL_PANEL, padx=40, pady=40)
        frame_form.pack(side="right", expand=True, fill="both")

        tk.Label(frame_form, text="Bienvenido", font=("Segoe UI", 24, "bold"),
                 fg=self.COL_TEXT, bg=self.COL_PANEL).pack(pady=(20, 10), anchor="w")

        tk.Label(frame_form, text="Ingrese sus credenciales", font=("Segoe UI", 10),
                 fg=self.COL_MUTED, bg=self.COL_PANEL).pack(pady=(0, 30), anchor="w")

        # Registro de Validaciones en tiempo real
        vcmd_usuario = self.ventana.register(self._validar_usuario_key)
        vcmd_pass = self.ventana.register(self._validar_password_key)

        # Campo Usuario
        tk.Label(frame_form, text="Usuario", font=("Segoe UI", 10, "bold"),
                 fg=self.COL_TEXT, bg=self.COL_PANEL).pack(anchor="w")

        self.entry_usuario = tk.Entry(frame_form, textvariable=self.usuario_var,
                                      font=("Segoe UI", 12), fg=self.COL_MUTED,
                                      validate="key", validatecommand=(vcmd_usuario, "%P"))
        self.entry_usuario.pack(fill="x", pady=(5, 20), ipady=5)
        self.entry_usuario.bind("<FocusIn>", self._on_focus_in_usuario)
        self.entry_usuario.bind("<FocusOut>", self._on_focus_out_usuario)

        # Campo Contraseña
        tk.Label(frame_form, text="Contraseña", font=("Segoe UI", 10, "bold"),
                 fg=self.COL_TEXT, bg=self.COL_PANEL).pack(anchor="w")

        self.entry_password = tk.Entry(frame_form, textvariable=self.password_var,
                                       font=("Segoe UI", 12), fg=self.COL_MUTED,
                                       validate="key", validatecommand=(vcmd_pass, "%P"))
        self.entry_password.pack(fill="x", pady=(5, 30), ipady=5)
        self.entry_password.bind("<FocusIn>", self._on_focus_in_pass)
        self.entry_password.bind("<FocusOut>", self._on_focus_out_pass)

        # Botón Acceso
        self.btn_login = tk.Button(frame_form, text="INICIAR SESIÓN",
                                   bg=self.COL_ACCENT, fg="white",
                                   bd=0, font=("Segoe UI", 12, "bold"),
                                   cursor="hand2", command=self.verificar)
        self.btn_login.pack(fill="x", ipady=10)

    # --- Lógica de Placeholders ---
    def _on_focus_in_usuario(self, event):
        if self.usuario_var.get() == self._placeholder_usuario:
            self.usuario_var.set("")
            self.entry_usuario.config(fg=self.COL_TEXT)

    def _on_focus_out_usuario(self, event):
        if not self.usuario_var.get().strip():
            self.usuario_var.set(self._placeholder_usuario)
            self.entry_usuario.config(fg=self.COL_MUTED)

    def _on_focus_in_pass(self, event):
        if self.password_var.get() == self._placeholder_pass:
            self.password_var.set("")
            self.entry_password.config(fg=self.COL_TEXT, show="*")

    def _on_focus_out_pass(self, event):
        if not self.password_var.get():
            self.entry_password.config(show="")
            self.password_var.set(self._placeholder_pass)
            self.entry_password.config(fg=self.COL_MUTED)

    # --- Validaciones de Teclado (Filtros) ---
    def _validar_usuario_key(self, valor_nuevo):
        """Usuario: Alfanumérico, máx 10 caracteres."""
        if not valor_nuevo or valor_nuevo == self._placeholder_usuario:
            return True
        if len(valor_nuevo) > 10:
            return False
        return valor_nuevo.isalnum()

    def _validar_password_key(self, valor_nuevo):
        """Contraseña: Alfanumérico, máx 12 caracteres."""
        if not valor_nuevo or valor_nuevo == self._placeholder_pass:
            return True
        if len(valor_nuevo) > 12:
            return False
        return valor_nuevo.isalnum()

    def _eventos(self):
        self.ventana.bind("<Return>", lambda e: self.verificar())

    # --- Verificación Final y Acceso ---
    def verificar(self):
        usuario = self.usuario_var.get().strip()
        password = self.password_var.get()

        if usuario == self._placeholder_usuario: usuario = ""
        if password == self._placeholder_pass: password = ""

        if not usuario or not password:
            messagebox.showwarning("Campos vacíos", "Por favor ingrese usuario y contraseña.")
            return

        # Validación lógica final
        if len(usuario) > 10 or not usuario.isalnum():
            messagebox.showerror("Usuario inválido",
                                 "El usuario debe tener máximo 10 caracteres (letras y números).")
            return

        if len(password) > 12 or not password.isalnum():
            messagebox.showerror("Contraseña inválida",
                                 "La contraseña debe tener máximo 12 caracteres (letras y números).")
            return

        login_proc = Login(usuario, password)
        datos = login_proc.validar()

        if not datos:
            messagebox.showerror("Error", "Usuario o contraseña incorrectos")
            return

        # Recuperación de datos según esquema descriptivo
        nombres = datos.get("nombres", "Usuario")
        apellidos = datos.get("apellidos", "")
        rol = datos.get("rol", "Personal")
        usuario_id = datos.get("id")  # Vinculado a id_usuario en la base de datos

        messagebox.showinfo("Acceso correcto", f"Bienvenido {nombres} {apellidos}\nRol: {rol}")

        self.ventana.quit()
        self.ventana.destroy()

        # Inicio de Menú Principal con paso de ID correcto
        root_menu = tk.Tk()
        # Se incluye usuario_id para evitar error 'unexpected keyword argument'
        menu = MainMenu(root_menu, nombres, apellidos, rol, usuario_id=usuario_id)
        menu.protocol("WM_DELETE_WINDOW", root_menu.destroy)
        root_menu.withdraw()
        menu.lift()
        menu.focus_force()
        root_menu.mainloop()