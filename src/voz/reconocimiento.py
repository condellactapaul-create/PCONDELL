
import json
import queue
from contextlib import contextmanager
from threading import Event

import sounddevice as sd
from vosk import Model, KaldiRecognizer


class ReconocimientoVoz:
    """Reconocimiento de comandos de voz sin conexión."""

    def __init__(self, ruta_modelo, microfono=1, frecuencia=16000):
        self.microfono = microfono
        self.frecuencia = frecuencia
        self.cola_audio = queue.Queue()
        self._silenciado = Event()

        print("Cargando modelo de reconocimiento de voz...")
        self.modelo = Model(ruta_modelo)
        self.reconocedor = KaldiRecognizer(
            self.modelo, self.frecuencia
        )

    def recibir_audio(self, indata, frames, tiempo, estado):
        if self._silenciado.is_set():
            return
        if estado:
            print(estado)

        self.cola_audio.put(bytes(indata))

    def escuchar(self, al_esperar=None):
        """Devuelve frases y permite comprobar plazos sin transcripciones.

        al_esperar debe ser breve: se ejecuta en el consumidor, no en el callback
        de audio, antes de cada espera acotada de la cola.
        """

        with sd.RawInputStream(
            samplerate=self.frecuencia,
            blocksize=8000,
            device=self.microfono,
            dtype="int16",
            channels=1,
            callback=self.recibir_audio
        ):
            while True:
                if al_esperar is not None:
                    al_esperar()
                # Espera acotada para atender Ctrl+C también durante el silencio.
                try:
                    datos = self.cola_audio.get(timeout=0.2)
                except queue.Empty:
                    continue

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

    @contextmanager
    def silenciar(self):
        """Descarta la entrada mientras se reproduce voz y limpia lo pendiente."""
        self._silenciado.set()
        try:
            yield
        finally:
            try:
                self.reiniciar()
            finally:
                self._silenciado.clear()
