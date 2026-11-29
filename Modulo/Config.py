import json

class Config:
    def __init__(self, archivo="config.json"):
        self.archivo = archivo

    def cargar(self):
        try:
            with open(self.archivo, "r") as f:
                return json.load(f)
        except FileNotFoundError:
            return {}

    def guardar(self, datos):
        with open(self.archivo, "w") as f:
            json.dump(datos, f, indent=4)
        return True