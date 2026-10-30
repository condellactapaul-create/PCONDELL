
import subprocess
import time


def hablar(texto):
    """Convierte texto en voz utilizando Windows."""

    print("PCONDELL:", texto)

    # Escapar caracteres especiales para PowerShell
    texto_seguro = texto.replace("'", "''")

    comando = (
        "Add-Type -AssemblyName System.Speech; "
        "$voz = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$voz.Volume = 100; "
        "$voz.Rate = 1; "
        f"$voz.Speak('{texto_seguro}'); "
        "$voz.Dispose()"
    )

    subprocess.run(
        ["powershell", "-NoProfile", "-Command", comando],
        check=False
    )

    time.sleep(0.5)
