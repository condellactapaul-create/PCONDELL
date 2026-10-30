
import json
import queue

import sounddevice as sd
from vosk import Model, KaldiRecognizer


class ReconocimientoVoz:
    """Reconocimiento de comandos de voz sin conexión."""

    def __init__(self, ruta_modelo, microfono=1, frecuencia=16000):
        self.microfono = microfono
        self.frecuencia = frecuencia
        self.cola_audio = queue.Queue()

        print("Cargando modelo de reconocimiento de voz...")
        self.modelo = Model(ruta_modelo)
        self.reconocedor = KaldiRecognizer(
            self.modelo, self.frecuencia
        )

    def recibir_audio(self, indata, frames, tiempo, estado):
        if estado:
            print(estado)

        self.cola_audio.put(bytes(indata))

    def escuchar(self):
        """Devuelve las frases reconocidas por Vosk."""

        with sd.RawInputStream(
            samplerate=self.frecuencia,
            blocksize=8000,
            device=self.microfono,
            dtype="int16",
            channels=1,
            callback=self.recibir_audio
        ):
            while True:
                datos = self.cola_audio.get()

                if self.reconocedor.AcceptWaveform(datos):
                    resultado = json.loads(
                        self.reconocedor.Result()
                    )

                    frase = resultado.get("text", "").strip()

                    if frase:
                        yield frase

    def reiniciar(self):
        """Descarta audio pendiente y reinicia Vosk."""

        while not self.cola_audio.empty():
            try:
                self.cola_audio.get_nowait()
            except queue.Empty:
                break

        self.reconocedor.Reset()
