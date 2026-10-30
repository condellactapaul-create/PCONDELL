import re


SALUDO = "Hola, estoy escuchando. ¿Qué necesitas?"
# Variantes explícitas: evitar coincidencias parciales y similitud difusa.
NOMBRES = frozenset({"pcondell", "pcondel", "con del", "con dell"})


class ActivacionVoz:
    """Una activación permite un comando reconocido; los desconocidos reintentan."""

    def __init__(self, ejecutar):
        self._ejecutar = ejecutar
        self.esperando_activacion = True

    def procesar(self, texto):
        normalizado = " ".join(re.sub(r"[^\w\s]", " ", texto.casefold()).split())
        if normalizado in NOMBRES:
            self.esperando_activacion = False
            return SALUDO, True
        if self.esperando_activacion or not normalizado:
            return None, True

        respuesta, continuar = self._ejecutar(texto)
        if respuesta is not None or not continuar:
            self.esperando_activacion = True
        return respuesta, continuar
