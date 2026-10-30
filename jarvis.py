
import json
import queue
import subprocess
import sounddevice as sd
import subprocess
from vosk import Model, KaldiRecognizer

# Dispositivos de audio comprobados en tu PC
MICROFONO = 1
ALTAVOCES = 5
FRECUENCIA = 16000

RUTA_MODELO = r"C:\Users\conde\Jarvis\vosk-model-small-es-0.42"

cola_audio = queue.Queue()

print("Cargando el modelo de voz...")
modelo = Model(RUTA_MODELO)
reconocedor = KaldiRecognizer(modelo, FRECUENCIA)


def hablar(texto):
    import time

    print("Jarvis:", texto)

    comando = (
        "Add-Type -AssemblyName System.Speech; "
        "$v = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$v.Volume = 100; "
        "$v.Rate = 1; "
        f"$v.Speak('{texto}'); "
        "$v.Dispose()"
    )

    subprocess.run(
        ["powershell", "-NoProfile", "-Command", comando],
        check=False
    )

    # Esperar a que termine el sonido de los altavoces
    time.sleep(0.5)

    # Descartar el audio capturado mientras Jarvis hablaba
    while not cola_audio.empty():
        try:
            cola_audio.get_nowait()
        except queue.Empty:
            break

    reconocedor.Reset()


def al_recibir_audio(indata, frames, tiempo, estado):
    if estado:
        print(estado)
    cola_audio.put(bytes(indata))

def ejecutar_comando(texto):
    texto = texto.lower().strip()
    print("Tú:", texto)

    if "jarvis" in texto:
        hablar("Hola. Estoy escuchando. ¿Qué necesitas?")
    elif "abre el bloc de notas" in texto or "abre bloc de notas" in texto:
        subprocess.Popen(["notepad.exe"])
        hablar("Abriendo el bloc de notas.")
    elif "abre la calculadora" in texto or "abre calculadora" in texto:
        subprocess.Popen(["calc.exe"])
        hablar("Abriendo la calculadora.")
    elif "qué hora es" in texto or "que hora es" in texto:
        from datetime import datetime
        hablar("Son las " + datetime.now().strftime("%H:%M"))
    elif "terminar jarvis" in texto or "cerrar jarvis" in texto:
        hablar("Hasta luego.")
        return False
    else:
        hablar("Todavía no tengo ese comando configurado.")

    return True

print("Jarvis está listo. Di Jarvis seguido de una orden.")
print("Ejemplo: Jarvis, abre la calculadora.")
print("Para salir, di: Jarvis, terminar Jarvis.")

continuar = True

try:
    with sd.RawInputStream(
        samplerate=FRECUENCIA,
        blocksize=8000,
        device=MICROFONO,
        dtype="int16",
        channels=1,
        callback=al_recibir_audio
    ):
        while continuar:
            datos = cola_audio.get()

            if reconocedor.AcceptWaveform(datos):
                resultado = json.loads(reconocedor.Result())
                frase = resultado.get("text", "")

                if frase:
                    continuar = ejecutar_comando(frase)

except KeyboardInterrupt:
    print("\nJarvis se ha detenido.")
except Exception as error:
    print("Se produjo un error:", error)
