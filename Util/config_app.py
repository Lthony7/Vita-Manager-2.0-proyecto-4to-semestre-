"""Configuración de aplicación (umbral stock bajo, etc.). Se guarda en config.json en la raíz del proyecto."""
import json
import os

CONFIG_FILENAME = "config.json"
DEFAULT_UMBRAL_STOCK = 50
DEFAULT_CAJA_HORA_INICIO = "08:00"
DEFAULT_CAJA_HORA_FIN = "17:00"
DEFAULT_SIDEBAR_ANCHO = 190
DEFAULT_SIDEBAR_ANCHO_COLAPSADO = 50


def _ruta_config():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, CONFIG_FILENAME)


def cargar():
    """Devuelve dict con la config (umbral_stock_bajo, etc.)."""
    ruta = _ruta_config()
    if not os.path.isfile(ruta):
        return {"umbral_stock_bajo": DEFAULT_UMBRAL_STOCK, "caja_hora_inicio": DEFAULT_CAJA_HORA_INICIO,
                "caja_hora_fin": DEFAULT_CAJA_HORA_FIN, "sidebar_ancho": DEFAULT_SIDEBAR_ANCHO,
                "sidebar_ancho_colapsado": DEFAULT_SIDEBAR_ANCHO_COLAPSADO}
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "umbral_stock_bajo" not in data:
            data["umbral_stock_bajo"] = DEFAULT_UMBRAL_STOCK
        if "caja_hora_inicio" not in data:
            data["caja_hora_inicio"] = DEFAULT_CAJA_HORA_INICIO
        if "caja_hora_fin" not in data:
            data["caja_hora_fin"] = DEFAULT_CAJA_HORA_FIN
        if "sidebar_ancho" not in data:
            data["sidebar_ancho"] = DEFAULT_SIDEBAR_ANCHO
        if "sidebar_ancho_colapsado" not in data:
            data["sidebar_ancho_colapsado"] = DEFAULT_SIDEBAR_ANCHO_COLAPSADO
        return data
    except Exception:
        return {"umbral_stock_bajo": DEFAULT_UMBRAL_STOCK}


def guardar(config_dict):
    """Guarda el dict de configuración en config.json."""
    ruta = _ruta_config()
    try:
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(config_dict, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False


def get_umbral_stock_bajo():
    """Devuelve el umbral de stock bajo (entero)."""
    data = cargar()
    try:
        return int(data.get("umbral_stock_bajo", DEFAULT_UMBRAL_STOCK))
    except (TypeError, ValueError):
        return DEFAULT_UMBRAL_STOCK


def set_umbral_stock_bajo(valor):
    """Guarda el umbral de stock bajo."""
    data = cargar()
    data["umbral_stock_bajo"] = int(valor)
    return guardar(data)


def get_caja_horario():
    """Devuelve (hora_inicio, hora_fin) en formato 'HH:MM'. Por defecto ('08:00', '17:00')."""
    data = cargar()
    inicio = data.get("caja_hora_inicio", DEFAULT_CAJA_HORA_INICIO) or DEFAULT_CAJA_HORA_INICIO
    fin = data.get("caja_hora_fin", DEFAULT_CAJA_HORA_FIN) or DEFAULT_CAJA_HORA_FIN
    return (str(inicio).strip(), str(fin).strip())


def get_sidebar_ancho():
    """Devuelve el ancho del sidebar en píxeles (80-350)."""
    data = cargar()
    try:
        v = int(data.get("sidebar_ancho", DEFAULT_SIDEBAR_ANCHO))
        return max(80, min(350, v))
    except (TypeError, ValueError):
        return DEFAULT_SIDEBAR_ANCHO


def set_sidebar_ancho(valor):
    """Guarda el ancho del sidebar expandido. valor: 80-350 píxeles."""
    data = cargar()
    v = max(80, min(350, int(valor)))
    data["sidebar_ancho"] = v
    return guardar(data)


def get_sidebar_ancho_colapsado():
    """Devuelve el ancho del sidebar retraído en píxeles (40-150)."""
    data = cargar()
    try:
        v = int(data.get("sidebar_ancho_colapsado", DEFAULT_SIDEBAR_ANCHO_COLAPSADO))
        return max(40, min(150, v))
    except (TypeError, ValueError):
        return DEFAULT_SIDEBAR_ANCHO_COLAPSADO


def set_sidebar_ancho_colapsado(valor):
    """Guarda el ancho del sidebar retraído. valor: 40-150 píxeles."""
    data = cargar()
    v = max(40, min(150, int(valor)))
    data["sidebar_ancho_colapsado"] = v
    return guardar(data)


def set_caja_horario(hora_inicio, hora_fin):
    """Guarda horario laboral de caja. hora_inicio y hora_fin en formato 'HH:MM' (ej. '08:00', '17:00')."""
    data = cargar()
    data["caja_hora_inicio"] = str(hora_inicio).strip()
    data["caja_hora_fin"] = str(hora_fin).strip()
    return guardar(data)


def get_empresa():
    """Devuelve dict con datos del negocio: nombre, ruc, direccion, telefono, email."""
    data = cargar()
    return {
        "nombre": data.get("empresa_nombre", ""),
        "ruc": data.get("empresa_ruc", ""),
        "direccion": data.get("empresa_direccion", ""),
        "telefono": data.get("empresa_telefono", ""),
        "email": data.get("empresa_email", ""),
    }


def set_empresa(nombre="", ruc="", direccion="", telefono="", email=""):
    """Guarda datos del negocio en config.json."""
    data = cargar()
    data["empresa_nombre"] = str(nombre or "").strip()
    data["empresa_ruc"] = str(ruc or "").strip()
    data["empresa_direccion"] = str(direccion or "").strip()
    data["empresa_telefono"] = str(telefono or "").strip()
    data["empresa_email"] = str(email or "").strip()
    return guardar(data)
