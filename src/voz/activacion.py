import re
from time import monotonic


SALUDO = "Hola, estoy escuchando. ¿Qué necesitas?"
# Variantes explícitas: evitar coincidencias parciales y similitud difusa.
NOMBRES = frozenset({"pcondell", "pcondel", "con del", "con dell"})


class ActivacionVoz:
    """Escucha temporal renovable por órdenes válidas, con reloj inyectable."""

    def __init__(self, ejecutar, reloj=monotonic, tiempo_inactividad=20):
        self._ejecutar = ejecutar
        self._reloj = reloj
        self._tiempo_inactividad = tiempo_inactividad
        self._limite = None
        self.esperando_activacion = True

    def actualizar(self):
        """Comprueba el plazo incluso cuando no hay transcripciones."""
        if self._limite is not None and self._reloj() >= self._limite:
            self._desactivar()
            print("PCONDELL: inactividad; esperando activación.")

    def _desactivar(self):
        self.esperando_activacion = True
        self._limite = None

    def _renovar(self):
        self.esperando_activacion = False
        self._limite = self._reloj() + self._tiempo_inactividad

    def procesar(self, texto):
        self.actualizar()
        normalizado = " ".join(re.sub(r"[^\w\s]", " ", texto.casefold()).split())
        if any(normalizado == f"{nombre} descansa" for nombre in NOMBRES):
            estaba_activo = not self.esperando_activacion
            self._desactivar()
            return ("De acuerdo, quedo esperando mi nombre." if estaba_activo else None), True
        if normalizado in NOMBRES:
            self._renovar()
            return SALUDO, True
        if self.esperando_activacion or not normalizado:
            return None, True

        respuesta, continuar = self._ejecutar(texto)
        if not continuar:
            self._desactivar()
        elif respuesta is not None:
            self._renovar()
        return respuesta, continuar
