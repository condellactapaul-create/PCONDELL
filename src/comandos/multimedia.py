"""Controles globales de Windows, sin API de Spotify ni dependencias externas."""

import ctypes
from ctypes import wintypes
import os
import re
import unicodedata


# WM_APPCOMMAND: reproducción y pausa explícitas, sin alternar el estado.
_ACCIONES = {
    "pon musica": (46, "Solicitud de reproducción enviada a Windows."),
    "reproduce musica": (46, "Solicitud de reproducción enviada a Windows."),
    "reproduce la musica": (46, "Solicitud de reproducción enviada a Windows."),
    "pausa la musica": (47, "Solicitud de pausa enviada a Windows."),
    "pausa musica": (47, "Solicitud de pausa enviada a Windows."),
    "siguiente cancion": (11, "Solicitud de siguiente canción enviada a Windows."),
    "cambia de cancion": (11, "Solicitud de siguiente canción enviada a Windows."),
    "cancion anterior": (12, "Solicitud de canción anterior enviada a Windows."),
}
for _verbo in ("sube", "subir", "aumenta"):
    for _destino in ("volumen", "el volumen"):
        _ACCIONES[f"{_verbo} {_destino}"] = (10, "Solicitud de subir el volumen enviada a Windows.")
for _verbo in ("baja", "bajar", "reduce"):
    for _destino in ("volumen", "el volumen"):
        _ACCIONES[f"{_verbo} {_destino}"] = (9, "Solicitud de bajar el volumen enviada a Windows.")


def _obtener_user32():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetShellWindow.argtypes = []
    user32.GetShellWindow.restype = wintypes.HWND
    user32.SendMessageTimeoutW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
        wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
    ]
    user32.SendMessageTimeoutW.restype = wintypes.LPARAM
    return user32


def _enviar_control(comando):
    """Envía una solicitud al shell, con espera máxima de un segundo.

    El éxito indica envío, no confirma cambios en el reproductor o volumen.
    """
    user32 = _obtener_user32()
    ventana = user32.GetShellWindow()
    if not ventana:
        raise OSError("No se encontró el shell de Windows.")
    resultado = ctypes.c_size_t()
    if not user32.SendMessageTimeoutW(
        ventana, 0x0319, ventana, comando << 16,
        0x0002, 1000, ctypes.byref(resultado),
    ):
        raise OSError("Windows no aceptó el mensaje multimedia a tiempo.")


def ejecutar_multimedia(texto):
    """Devuelve (respuesta, continuar); una orden desconocida no tiene efectos."""
    texto = "".join(c for c in unicodedata.normalize("NFD", texto.casefold())
                    if not unicodedata.combining(c))
    texto = " ".join(re.sub(r"[^\w\s]", " ", texto).split())
    if texto in ("abre spotify", "abrir spotify"):
        try:
            os.startfile("spotify:")
        except OSError:
            return "No pude abrir Spotify. Comprueba que esté instalado y asociado a spotify.", True
        return "Solicitud de abrir Spotify enviada a Windows.", True

    accion = _ACCIONES.get(texto)
    if accion is None:
        return None, True
    comando, respuesta = accion
    try:
        _enviar_control(comando)
    except OSError:
        return "No pude enviar el control multimedia a Windows.", True
    return respuesta, True
