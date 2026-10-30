import queue
import unittest
from contextlib import contextmanager
from threading import Event
from unittest.mock import Mock, call, patch

from src.main import atender, main
from src.voz.activacion import ActivacionVoz, NOMBRES, SALUDO
from src.voz.reconocimiento import ReconocimientoVoz


class ActivacionTests(unittest.TestCase):
    def setUp(self):
        self.ejecutar = Mock(return_value=("Respuesta", True))
        self.activacion = ActivacionVoz(self.ejecutar)

    def test_ignora_comandos_antes_del_nombre(self):
        for frase in ("abre calculadora", "qué hora es", "cerrar pcondell", "cerrar"):
            self.assertEqual(self.activacion.procesar(frase), (None, True))
        self.ejecutar.assert_not_called()

    def test_variantes_del_nombre(self):
        for nombre in NOMBRES:
            with self.subTest(nombre=nombre):
                activacion = ActivacionVoz(self.ejecutar)
                self.assertEqual(activacion.procesar(f" {nombre.upper()}! "), (SALUDO, True))
                self.assertFalse(activacion.esperando_activacion)
        self.ejecutar.assert_not_called()

    def test_no_activa_por_fragmentos_o_menciones(self):
        for frase in ("con", "del", "hablo con del mañana", "pcondellista", ""):
            self.assertEqual(self.activacion.procesar(frase), (None, True))
            self.assertTrue(self.activacion.esperando_activacion)

    def test_un_comando_por_activacion(self):
        self.activacion.procesar("con del")
        self.assertEqual(self.activacion.procesar("abre calculadora"), ("Respuesta", True))
        self.assertTrue(self.activacion.esperando_activacion)
        self.assertEqual(self.activacion.procesar("qué hora es"), (None, True))
        self.ejecutar.assert_called_once_with("abre calculadora")
        self.activacion.procesar("pcondell")
        self.activacion.procesar("qué hora es")
        self.assertEqual(self.ejecutar.call_count, 2)

    def test_desconocidos_y_vacios_permiten_reintentar(self):
        self.activacion.procesar("pcondell")
        self.ejecutar.return_value = (None, True)
        self.activacion.procesar("orden desconocida")
        self.activacion.procesar("")
        self.assertFalse(self.activacion.esperando_activacion)
        self.ejecutar.assert_called_once_with("orden desconocida")

    def test_activacion_repetida_no_es_comando(self):
        self.activacion.procesar("pcondell")
        self.assertEqual(self.activacion.procesar("con del"), (SALUDO, True))
        self.ejecutar.assert_not_called()

    def test_salida_tras_activacion(self):
        self.ejecutar.return_value = ("Hasta luego.", False)
        self.activacion.procesar("pcondell")
        self.assertEqual(self.activacion.procesar("cerrar pcondell"), ("Hasta luego.", False))


class IntegracionTests(unittest.TestCase):
    def test_bucle_silencia_saludo_y_respuesta_y_cierra_generador(self):
        asistente = Mock()
        cerrado = []
        def frases():
            try:
                yield from ("abre calculadora", "con del", "qué hora es",
                            "cerrar", "pcondell", "cerrar pcondell", "abre calculadora")
            finally:
                cerrado.append(True)
        asistente.escuchar.return_value = frases()
        hablando = []
        @contextmanager
        def silenciar():
            hablando.append(True)
            try:
                yield
            finally:
                hablando.pop()
        asistente.silenciar.side_effect = silenciar
        with patch("src.main.ejecutar_comando", side_effect=[("Son las 12:00.", True),
                                                            ("Hasta luego.", False)]) as ejecutar:
            with patch("src.main.hablar", side_effect=lambda texto: self.assertTrue(hablando)) as voz:
                atender(asistente)
        self.assertEqual(ejecutar.call_args_list, [call("qué hora es"), call("cerrar pcondell")])
        self.assertEqual(voz.call_args_list,
                         [call(SALUDO), call("Son las 12:00."), call(SALUDO), call("Hasta luego.")])
        self.assertEqual(cerrado, [True])

    def test_ctrl_c_durante_arranque_o_escucha(self):
        with patch("src.main._iniciar", side_effect=KeyboardInterrupt):
            main()

    def test_ctrl_c_libera_generador(self):
        asistente = Mock()
        cerrado = []
        def frases():
            try:
                yield "pcondell"
            finally:
                cerrado.append(True)
        asistente.escuchar.return_value = frases()
        with patch("src.main.ActivacionVoz") as estado:
            estado.return_value.procesar.side_effect = KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                atender(asistente)
        self.assertEqual(cerrado, [True])


class AudioTests(unittest.TestCase):
    def setUp(self):
        # Evitar inicializar Vosk y dispositivos reales.
        self.audio = ReconocimientoVoz.__new__(ReconocimientoVoz)
        self.audio.cola_audio = queue.Queue()
        self.audio._silenciado = Event()
        self.audio.reconocedor = Mock()

    def test_descarta_audio_durante_voz_y_limpia_pendientes(self):
        self.audio.recibir_audio(b"pendiente", 0, None, None)
        with self.audio.silenciar():
            self.audio.recibir_audio(b"voz propia", 0, None, None)
            self.assertEqual(self.audio.cola_audio.qsize(), 1)
        self.assertTrue(self.audio.cola_audio.empty())
        self.audio.reconocedor.Reset.assert_called_once_with()
        self.audio.recibir_audio(b"orden nueva", 0, None, None)
        self.assertEqual(self.audio.cola_audio.get_nowait(), b"orden nueva")

    def test_restauracion_si_falla_la_voz(self):
        with self.assertRaises(RuntimeError):
            with self.audio.silenciar():
                raise RuntimeError("fallo simulado")
        self.assertFalse(self.audio._silenciado.is_set())
        self.audio.reconocedor.Reset.assert_called_once_with()

    def test_espera_acotada_y_cierre_del_stream_con_ctrl_c(self):
        self.audio.microfono = 1
        self.audio.frecuencia = 16000
        self.audio.cola_audio = Mock()
        self.audio.cola_audio.get.side_effect = [queue.Empty, KeyboardInterrupt]
        with patch("src.voz.reconocimiento.sd.RawInputStream") as stream:
            with self.assertRaises(KeyboardInterrupt):
                next(self.audio.escuchar())
        self.assertEqual(self.audio.cola_audio.get.call_args_list,
                         [call(timeout=0.2), call(timeout=0.2)])
        stream.return_value.__exit__.assert_called_once()


if __name__ == "__main__":
    unittest.main()
