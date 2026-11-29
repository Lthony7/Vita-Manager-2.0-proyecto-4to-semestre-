import os
import tkinter as tk
from PIL import ImageTk, Image


def leer_imagen(path, size):
    return ImageTk.PhotoImage(Image.open(path).resize(size, Image.Resampling.LANCZOS))


def centrar_ventana(ventana, aplicacion_largo, aplicacion_ancho):
    ventana.update_idletasks()
    pantalla_ancho = ventana.winfo_screenwidth()
    pantalla_largo = ventana.winfo_screenheight()
    x = int((pantalla_ancho - aplicacion_ancho) / 2)
    y = int((pantalla_largo - aplicacion_largo) / 2)
    return ventana.geometry(f"{aplicacion_ancho}x{aplicacion_largo}+{x}+{y}")


def _normalize_fill(fill):
    if fill == "white" or not (isinstance(fill, str) and fill.startswith("#")):
        return "#ffffff"
    fill_hex = fill.lstrip("#")
    return tuple(int(fill_hex[i:i+2], 16) for i in (0, 2, 4)) if len(fill_hex) >= 6 else (255, 255, 255)


def add_watermark(parent, path="Imagenes/icono_marca.agua.png", size=(260, 260), bg_color=None, opacity=0.35):
    """
    Inserta el logo como fondo centrado en paneles con fondo blanco (formularios).
    Opacidad por defecto 0.35 para que sea visible sin tapar el contenido.
    """
    try:
        base, ext = os.path.splitext(path)
        if not os.path.isfile(path) and os.path.isfile(base + ".PNG"):
            path = base + ".PNG"
        img_raw = Image.open(path).convert("RGBA")
        img_resized = img_raw.resize(size, Image.Resampling.LANCZOS)
        if opacity < 1.0:
            alpha = img_resized.split()[3]
            alpha = alpha.point(lambda p: int(p * opacity))
            img_resized.putalpha(alpha)
        try:
            fill = bg_color or parent.cget("background")
        except Exception:
            fill = "#ffffff"
        rgb = _normalize_fill(fill) if isinstance(fill, str) else fill
        if isinstance(rgb, str):
            rgb = (255, 255, 255)
        w, h = img_resized.size
        fondo = Image.new("RGBA", (w, h), (*rgb, 255))
        out = Image.alpha_composite(fondo, img_resized)
        out_rgb = Image.new("RGB", out.size, rgb)
        out_rgb.paste(out, mask=out.split()[3])
        wm_photo = ImageTk.PhotoImage(out_rgb)
        fill_hex = fill if isinstance(fill, str) and fill.startswith("#") else "#ffffff"
        label_bg = tk.Label(parent, image=wm_photo, bg=fill_hex)
        label_bg.image = wm_photo
        label_bg.place(relx=0.5, rely=0.5, anchor="center")
        label_bg.lower()
        return label_bg
    except Exception as e:
        print(f"Error al cargar logo de fondo en {path}: {e}")
        return None


def _resolve_logo_path(logo_path):
    """Resuelve la ruta del logo desde la raíz del proyecto."""
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in (logo_path, "Imagenes/icono_marca.agua.png", "Imagenes/icono_marca.agua.PNG"):
        p = os.path.join(root_dir, name) if not os.path.isabs(name) else name
        if os.path.isfile(p):
            return p
        base, ext = os.path.splitext(p)
        if os.path.isfile(base + ".PNG"):
            return base + ".PNG"
        if os.path.isfile(base + ".png"):
            return base + ".png"
    return os.path.join(root_dir, "Imagenes", "icono_marca.agua.png")


def create_card_with_logo(parent, bg_color="#ffffff", logo_path="Imagenes/icono_marca.agua.png",
                           logo_size=(280, 280), logo_opacity=0.5):
    """
    Crea un Canvas con el logo centrado en el formulario (como marca de agua) y un Frame
    de contenido que ocupa todo el espacio. El logo se dibuja encima para verse en el centro.
    Devuelve (canvas, content_frame).
    """
    fill = bg_color if isinstance(bg_color, str) and bg_color.startswith("#") else "#ffffff"
    try:
        rgb = _normalize_fill(fill) if isinstance(bg_color, str) else bg_color
        if isinstance(rgb, str):
            rgb = (255, 255, 255)
        path = _resolve_logo_path(logo_path)
        img_raw = Image.open(path).convert("RGBA")
        img_resized = img_raw.resize(logo_size, Image.Resampling.LANCZOS)
        if logo_opacity < 1.0:
            alpha = img_resized.split()[3]
            alpha = alpha.point(lambda p: int(p * logo_opacity))
            img_resized.putalpha(alpha)
        w, h = img_resized.size
        fondo = Image.new("RGBA", (w, h), (*rgb, 255))
        out = Image.alpha_composite(fondo, img_resized)
        out_rgb = Image.new("RGB", out.size, rgb)
        out_rgb.paste(out, mask=out.split()[3])
        logo_photo = ImageTk.PhotoImage(out_rgb)

        canvas = tk.Canvas(parent, bg=fill, highlightthickness=0)
        content_frame = tk.Frame(canvas, bg=fill)

        def _redraw(cw=None, ch=None):
            cw = cw or canvas.winfo_width()
            ch = ch or canvas.winfo_height()
            if cw <= 2 or ch <= 2:
                return
            canvas.delete("all")
            # Logo en franja inferior (las ventanas en Canvas se dibujan encima; aquí el logo SÍ se ve)
            canvas.create_image(cw // 2, ch - 80, image=logo_photo, tags="logo")
            # Contenido en la parte superior para no tapar el logo
            fw, fh = max(200, cw - 40), max(150, ch - 100)
            canvas.create_window(cw // 2, 0, window=content_frame, anchor="n", width=fw, height=fh)

        def _do_redraw():
            canvas.update_idletasks()
            _redraw(canvas.winfo_width(), canvas.winfo_height())

        canvas.bind("<Configure>", lambda e: _redraw(e.width, e.height))
        canvas.logo_image = logo_photo
        canvas.after_idle(_do_redraw)
        canvas.after(200, _do_redraw)
        canvas.after(500, _do_redraw)
        return canvas, content_frame
    except Exception as e:
        print(f"Error al crear panel con logo {logo_path}: {e}")
        fallback = tk.Frame(parent, bg=fill if isinstance(bg_color, str) else "#ffffff")
        return fallback, fallback