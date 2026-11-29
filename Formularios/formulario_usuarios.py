"""
Vista de Gestión de Usuarios Actualizada.
Ajustada para usar id_usuario y nombres descriptivos según BD.
"""
import tkinter as tk
from tkinter import ttk, messagebox
from Modulo.Usuarios import Usuarios


class UsuariosView(tk.Frame):
    def __init__(self, parent, rol_actual=None, palette=None, usuario_id=None):
        super().__init__(parent)
        self.pack(fill="both", expand=True)
        self.rol_actual = (rol_actual or "").strip().lower()
        self.usuario_id = usuario_id

        p = palette if palette else {}
        self.COL_BG = p.get("COL_BG", "#fdf2f8")
        self.COL_PANEL = p.get("COL_PANEL", "#fce7f3")
        self.COL_TEXT = p.get("COL_TEXT", "#1e293b")
        self.COL_ACCENT = p.get("COL_ACCENT", "#a855f7")
        self.COL_BTN = p.get("COL_BTN", "#6366f1")

        self.configure(bg=self.COL_BG)
        # Inicializamos el modelo (asegúrate que Modulo.Usuarios use id_usuario internamente)
        self.modelo = Usuarios(rol_actual=rol_actual or "Administrador")

        # Variables de control
        self.var_id_usuario = tk.StringVar(value="")  # Cambiado de var_id a var_id_usuario
        self.var_usuario_nombre = tk.StringVar()
        self.var_rol = tk.StringVar()

        self._build_ui()
        self.cargar_todos()

    def _build_ui(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Encabezado
        header = tk.Frame(self, bg=self.COL_PANEL, padx=20, pady=15)
        header.grid(row=0, column=0, sticky="ew")
        tk.Label(header, text="GESTIÓN DE USUARIOS", bg=self.COL_PANEL,
                 fg=self.COL_TEXT, font=("Segoe UI", 14, "bold")).pack(side="left")

        # Cuerpo principal
        body = tk.Frame(self, bg=self.COL_BG, padx=20, pady=20)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, minsize=220, weight=0)
        body.grid_columnconfigure(1, weight=1)

        # --- Panel Izquierdo: Edición ---
        panel = tk.LabelFrame(body, text=" Edición ", bg="white", padx=15, pady=15,
                              font=("Segoe UI", 10, "bold"))
        panel.grid(row=0, column=0, sticky="nsew")

        # Input ID (Solo lectura)
        tk.Label(panel, text="ID Usuario:", bg="white").pack(anchor="w")
        tk.Entry(panel, textvariable=self.var_id_usuario, state="readonly").pack(fill="x", pady=5)

        # Input Nombre de Usuario con validación
        tk.Label(panel, text="Usuario (letras):", bg="white").pack(anchor="w")
        vcmd_u = self.winfo_toplevel().register(lambda v: (len(v) <= 10 and v.isalpha()) if v else True)
        tk.Entry(panel, textvariable=self.var_usuario_nombre, validate="key",
                 validatecommand=(vcmd_u, "%P")).pack(fill="x", pady=5)

        # Input Rol
        tk.Label(panel, text="Rol:", bg="white").pack(anchor="w")
        self.cb_rol = ttk.Combobox(panel, textvariable=self.var_rol,
                                   values=["Administrador", "Vendedor", "Bodega"],
                                   state="readonly")
        self.cb_rol.pack(fill="x", pady=5)

        # Botones de Acción
        btn_style = {"bg": self.COL_BTN, "fg": "white", "relief": "flat", "pady": 8,
                     "font": ("Segoe UI", 9, "bold"), "cursor": "hand2"}

        tk.Button(panel, text="ACTUALIZAR", command=self.actualizar_usuario, **btn_style).pack(fill="x", pady=(15, 5))
        tk.Button(panel, text="ELIMINAR", command=self.eliminar_usuario, **btn_style).pack(fill="x", pady=(0, 5))
        tk.Button(panel, text="Cambiar contraseña", command=self._cambiar_password,
                  bg=self.COL_PANEL, fg=self.COL_TEXT, relief="flat", pady=6, font=("Segoe UI", 9), cursor="hand2").pack(fill="x", pady=(0, 15))

        if self.rol_actual == "administrador":
            tk.Button(panel, text="+ NUEVO USUARIO", command=self.abrir_formulario_registro,
                      bg=self.COL_ACCENT, fg="white", relief="flat", pady=10,
                      font=("Segoe UI", 9, "bold")).pack(fill="x")

        # --- Panel Derecho: Tabla ---
        frame_tabla = tk.Frame(body, bg=self.COL_BG)
        frame_tabla.grid(row=0, column=1, sticky="nsew", padx=(15, 0))
        frame_tabla.grid_rowconfigure(0, weight=1)
        frame_tabla.grid_columnconfigure(0, weight=1)

        # Columnas descriptivas según tu imagen
        cols = ("id_usuario", "nombre_usuario", "rol", "nombres", "apellidos")
        self.tree = ttk.Treeview(frame_tabla, columns=cols, show="headings")

        anchos = [("id_usuario", "ID", 50), ("nombre_usuario", "Usuario", 100),
                  ("rol", "Rol", 100), ("nombres", "Nombres", 150), ("apellidos", "Apellidos", 150)]

        for col, txt, w in anchos:
            self.tree.heading(col, text=txt)
            self.tree.column(col, anchor="center", width=w)

        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.seleccionar)

    # ================= FUNCIONES DE LÓGICA =================

    def cargar_todos(self):
        """Limpia la tabla y carga los datos desde el modelo."""
        self.tree.delete(*self.tree.get_children())
        try:
            usuarios = self.modelo.listar()
            for u in usuarios:
                self.tree.insert("", "end", values=u)
        except Exception as e:
            print(f"Error al cargar usuarios: {e}")

    def seleccionar(self, event):
        """Carga los datos de la fila seleccionada en los campos de edición."""
        item = self.tree.focus()
        if not item:
            return

        valores = self.tree.item(item, "values")
        # valores: (id_usuario, nombre_usuario, rol, nombres, apellidos)
        self.var_id_usuario.set(valores[0])
        self.var_usuario_nombre.set(valores[1])
        self.var_rol.set(valores[2])

    def abrir_formulario_registro(self):
        """Ventana emergente para crear un nuevo usuario."""
        win = tk.Toplevel(self)
        win.title("Nuevo Usuario")
        win.geometry("380x520")
        win.grab_set()

        cont = tk.Frame(win, bg="white", padx=25, pady=20)
        cont.pack(fill="both", expand=True)

        # Variables locales para el formulario
        u, p, n, a, r = [tk.StringVar() for _ in range(5)]

        # Validaciones
        vcmd_u = win.register(lambda v: (len(v) <= 10 and v.isalpha()) if v else True)
        vcmd_p = win.register(lambda v: (len(v) <= 10 and v.isdigit()) if v else True)

        tk.Label(cont, text="Nombre de Usuario (Letras)", bg="white").pack(anchor="w")
        tk.Entry(cont, textvariable=u, validate="key", validatecommand=(vcmd_u, "%P")).pack(fill="x", pady=5)

        tk.Label(cont, text="Contraseña (Números)", bg="white").pack(anchor="w")
        tk.Entry(cont, textvariable=p, show="*", validate="key", validatecommand=(vcmd_p, "%P")).pack(fill="x", pady=5)

        tk.Label(cont, text="Nombres", bg="white").pack(anchor="w")
        tk.Entry(cont, textvariable=n).pack(fill="x", pady=5)

        tk.Label(cont, text="Apellidos", bg="white").pack(anchor="w")
        tk.Entry(cont, textvariable=a).pack(fill="x", pady=5)

        tk.Label(cont, text="Rol", bg="white").pack(anchor="w")
        ttk.Combobox(cont, textvariable=r, values=["Administrador", "Vendedor", "Bodega"], state="readonly").pack(
            fill="x", pady=5)

        def guardar():
            if not all([u.get(), p.get(), n.get(), a.get(), r.get()]):
                messagebox.showwarning("Atención", "Complete todos los campos.")
                return

            # Llamada al modelo con parámetros actualizados
            ok = self.modelo.nuevo_usuario(u.get().strip(), p.get(), r.get(), n.get().strip(), a.get().strip())
            if ok:
                messagebox.showinfo("Éxito", "Usuario creado.")
                self.cargar_todos()
                win.destroy()
            else:
                messagebox.showerror("Error", "No se pudo crear el usuario (posiblemente ya existe).")

        tk.Button(cont, text="GUARDAR USUARIO", command=guardar, bg=self.COL_BTN, fg="white",
                  pady=10, relief="flat", font=("Segoe UI", 10, "bold")).pack(fill="x", pady=20)

    def actualizar_usuario(self):
        if not self.var_id_usuario.get():
            messagebox.showwarning("Selección", "Seleccione un usuario de la lista.")
            return

        # Llamada al modelo usando id_usuario
        try:
            id_val = int(self.var_id_usuario.get())
            usuario_val = self.var_usuario_nombre.get().strip()
            rol_val = self.var_rol.get()

            self.modelo.actualizar(id_val, usuario_val, rol_val)
            self.cargar_todos()
            messagebox.showinfo("Éxito", "Usuario actualizado correctamente.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo actualizar: {e}")

    def _cambiar_password(self):
        """Permite al usuario en sesión cambiar su propia contraseña (debe seleccionarse a sí mismo)."""
        id_sel = self.var_id_usuario.get()
        if not id_sel:
            messagebox.showwarning("Contraseña", "Seleccione un usuario de la lista.")
            return
        try:
            id_sel = int(id_sel)
        except ValueError:
            return
        if self.usuario_id and int(self.usuario_id) != id_sel:
            messagebox.showinfo("Contraseña", "Solo puede cambiar la contraseña de su propio usuario. Seleccione su fila en la tabla.")
            return
        win = tk.Toplevel(self)
        win.title("Cambiar contraseña")
        win.geometry("360x220")
        win.grab_set()
        win.configure(bg="white")
        f = tk.Frame(win, bg="white", padx=20, pady=20)
        f.pack(fill="both", expand=True)
        v_actual = tk.StringVar()
        v_nueva = tk.StringVar()
        v_confirmar = tk.StringVar()
        tk.Label(f, text="Contraseña actual:", bg="white", font=("Segoe UI", 10)).pack(anchor="w")
        tk.Entry(f, textvariable=v_actual, show="*", font=("Segoe UI", 11)).pack(fill="x", pady=4)
        tk.Label(f, text="Nueva contraseña:", bg="white", font=("Segoe UI", 10)).pack(anchor="w", pady=(8, 0))
        tk.Entry(f, textvariable=v_nueva, show="*", font=("Segoe UI", 11)).pack(fill="x", pady=4)
        tk.Label(f, text="Confirmar nueva:", bg="white", font=("Segoe UI", 10)).pack(anchor="w", pady=(8, 0))
        tk.Entry(f, textvariable=v_confirmar, show="*", font=("Segoe UI", 11)).pack(fill="x", pady=4)
        def ok():
            if not v_actual.get():
                messagebox.showwarning("Contraseña", "Ingrese la contraseña actual.", parent=win)
                return
            if v_nueva.get() != v_confirmar.get():
                messagebox.showwarning("Contraseña", "La nueva contraseña y la confirmación no coinciden.", parent=win)
                return
            ok_res, msg = self.modelo.cambiar_password(id_sel, v_actual.get(), v_nueva.get())
            if ok_res:
                messagebox.showinfo("Contraseña", "Contraseña actualizada correctamente.", parent=win)
                win.destroy()
            else:
                messagebox.showerror("Contraseña", msg or "No se pudo cambiar.", parent=win)
        tk.Button(f, text="Cambiar contraseña", command=ok, bg=self.COL_BTN, fg="white",
                  relief="flat", pady=8, font=("Segoe UI", 10, "bold"), cursor="hand2").pack(fill="x", pady=(12, 0))
        tk.Button(f, text="Cancelar", command=win.destroy, bg="#e5e7eb", fg=self.COL_TEXT,
                  relief="flat", cursor="hand2").pack(fill="x", pady=(6, 0))

    def eliminar_usuario(self):
        id_val = self.var_id_usuario.get()
        if not id_val:
            return

        if messagebox.askyesno("Confirmar", f"¿Está seguro de eliminar al usuario con ID {id_val}?"):
            try:
                self.modelo.eliminar(int(id_val))
                self.var_id_usuario.set("")
                self.var_usuario_nombre.set("")
                self.cargar_todos()
                messagebox.showinfo("Éxito", "Usuario eliminado.")
            except Exception as e:
                messagebox.showerror("Error", str(e))