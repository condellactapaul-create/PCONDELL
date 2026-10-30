
import re
import subprocess
from datetime import datetime

from src.comandos.multimedia import ejecutar_multimedia


_APLICACIONES = {
    "calculadora": ("calc.exe", "la calculadora"),
    "bloc de notas": ("notepad.exe", "el bloc de notas"),
}
# Conservar los objetos originales evita buscar procesos ajenos por nombre o PID.
_procesos = {nombre: [] for nombre in _APLICACIONES}


def _abrir(nombre):
    ejecutable, descripcion = _APLICACIONES[nombre]
    try:
        proceso = subprocess.Popen([ejecutable])
    except OSError:
        return f"No pude abrir {descripcion}.", True
    _procesos[nombre] = [p for p in _procesos[nombre] if p.poll() is None]
    _procesos[nombre].append(proceso)
    return f"Abriendo {descripcion}.", True


def _cerrar(nombre):
    _, descripcion = _APLICACIONES[nombre]
    activos = [p for p in _procesos[nombre] if p.poll() is None]
    _procesos[nombre] = activos
    if not activos:
        return f"No tengo un proceso propio activo de {descripcion} para cerrar.", True

    pendientes = []
    for proceso in activos:
        try:
            proceso.terminate()
            proceso.wait(timeout=3)
        except (OSError, subprocess.TimeoutExpired):
            if proceso.poll() is None:
                pendientes.append(proceso)
    _procesos[nombre] = pendientes
    if pendientes:
        return f"No pude confirmar el cierre de {descripcion}.", True
    return f"Se ha cerrado {descripcion}.", True


def ejecutar_comando(texto):
    """Devuelve (respuesta, continuar), actuando solo sobre procesos propios.

    El cierre termina procesos sin guardar documentos. Si Windows delegó la
    apertura a otro proceso, no se intenta seguirlo ni cerrar esa instancia.
    """
    texto = " ".join(re.sub(r"[^\w\s]", " ", texto.lower()).split())
    texto = re.sub(r"^pcondell\s+", "", texto)

    if re.fullmatch(r"(?:cerrar|cierra|terminar|salir)(?: pcondell)?", texto):
        return "Hasta luego.", False

    comando = re.fullmatch(
        r"(abre|abrir|cierra|cerrar) (?:la |el )?(calculadora|bloc de notas)", texto
    )
    if comando:
        accion, nombre = comando.groups()
        return _abrir(nombre) if accion in ("abre", "abrir") else _cerrar(nombre)

    if texto in ("qué hora es", "que hora es"):
        return f"Son las {datetime.now().strftime('%H:%M')}.", True

    return ejecutar_multimedia(texto)
