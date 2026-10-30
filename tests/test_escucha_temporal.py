import queue
import unittest
from unittest.mock import Mock, patch

from src.voz.activacion import ActivacionVoz, NOMBRES, SALUDO
from src.voz.reconocimiento import ReconocimientoVoz
from src.main import atender


class EscuchaTemporalTests(unittest.TestCase):
    def setUp(self):
        self.reloj = Mock(return_value=100.0)
        self.ejecutar = Mock(return_value=("Hecho.", True))
        self.estado = ActivacionVoz(self.ejecutar, reloj=self.reloj)

    def test_vence_exactamente_a_los_20_segundos_sin_frases(self):
        self.estado.procesar("pcondell")
        self.reloj.return_value = 119.999
        self.estado.actualizar()
        self.assertFalse(self.estado.esperando_activacion)
        self.reloj.return_value = 120.0
        self.estado.actualizar()
        self.assertTrue(self.estado.esperando_activacion)
        self.assertEqual(self.estado.procesar("pon música"), (None, True))
        self.ejecutar.assert_not_called()

    def test_varias_ordenes_renuevan_el_plazo(self):
        self.estado.procesar("pcondell")
        for instante, orden in ((119, "pon música"), (138, "siguiente canción"),
                                (157, "baja el volumen")):
            self.reloj.return_value = instante
            self.assertEqual(self.estado.procesar(orden), ("Hecho.", True))
        self.reloj.return_value = 176.9
        self.estado.actualizar()
        self.assertFalse(self.estado.esperando_activacion)
        self.reloj.return_value = 177
        self.estado.actualizar()
        self.assertTrue(self.estado.esperando_activacion)
        self.assertEqual(self.ejecutar.call_count, 3)

    def test_desconocidos_y_vacios_no_renuevan(self):
        self.estado.procesar("pcondell")
        self.ejecutar.return_value = (None, True)
        self.reloj.return_value = 119
        self.estado.procesar("orden desconocida")
        self.estado.procesar("")
        self.reloj.return_value = 120
        self.estado.actualizar()
        self.assertTrue(self.estado.esperando_activacion)
        self.ejecutar.assert_called_once_with("orden desconocida")

    def test_orden_al_vencer_no_se_ejecuta_y_puede_reactivarse(self):
        self.estado.procesar("pcondell")
        self.reloj.return_value = 120
        self.assertEqual(self.estado.procesar("abre calculadora"), (None, True))
        self.ejecutar.assert_not_called()
        self.assertEqual(self.estado.procesar("con del"), (SALUDO, True))
        self.assertEqual(self.estado.procesar("abre calculadora"), ("Hecho.", True))

    def test_nombre_activo_renueva_sin_ejecutar(self):
        self.estado.procesar("pcondell")
        self.reloj.return_value = 119
        self.assertEqual(self.estado.procesar("con del"), (SALUDO, True))
        self.reloj.return_value = 120
        self.estado.actualizar()
        self.assertFalse(self.estado.esperando_activacion)
        self.ejecutar.assert_not_called()

    def test_descansa_con_todas_las_variantes(self):
        for nombre in NOMBRES:
            with self.subTest(nombre=nombre):
                self.estado.procesar(nombre)
                respuesta, continuar = self.estado.procesar(f"{nombre.upper()}, descansa.")
                self.assertIn("esperando mi nombre", respuesta)
                self.assertTrue(continuar)
                self.assertTrue(self.estado.esperando_activacion)
                self.assertEqual(self.estado.procesar("pon música"), (None, True))
        self.ejecutar.assert_not_called()

    def test_descansa_en_espera_no_activa(self):
        self.assertEqual(self.estado.procesar("pcondell descansa"), (None, True))
        self.assertTrue(self.estado.esperando_activacion)
        self.ejecutar.assert_not_called()

    def test_cerrar_sigue_finalizando(self):
        self.estado.procesar("pcondell")
        self.ejecutar.return_value = ("Hasta luego.", False)
        self.assertEqual(self.estado.procesar("cerrar pcondell"), ("Hasta luego.", False))
        self.assertTrue(self.estado.esperando_activacion)

    def test_audio_comprueba_plazo_sin_transcripciones(self):
        for con_audio in (False, True):
            with self.subTest(con_audio=con_audio):
                self.reloj.return_value = 100
                self.estado.procesar("pcondell")
                audio = ReconocimientoVoz.__new__(ReconocimientoVoz)
                audio.microfono = 1
                audio.frecuencia = 16000
                audio.cola_audio = Mock()
                audio.reconocedor = Mock()
                audio.reconocedor.AcceptWaveform.return_value = False
                def recibir(timeout):
                    if self.reloj.return_value == 100:
                        self.reloj.return_value = 120
                        if con_audio:
                            return b"silencio"
                        raise queue.Empty
                    self.assertTrue(self.estado.esperando_activacion)
                    raise KeyboardInterrupt
                audio.cola_audio.get.side_effect = recibir
                with patch("src.voz.reconocimiento.sd.RawInputStream"):
                    with self.assertRaises(KeyboardInterrupt):
                        next(audio.escuchar(al_esperar=self.estado.actualizar))
                self.assertTrue(self.estado.esperando_activacion)

    def test_main_conecta_comprobacion_periodica(self):
        asistente = Mock()
        asistente.escuchar.return_value = iter(())
        # Un generador dispone de close, como el reconocedor real.
        asistente.escuchar.return_value = (frase for frase in ())
        with patch("src.main.ActivacionVoz", return_value=self.estado):
            atender(asistente)
        asistente.escuchar.assert_called_once_with(al_esperar=self.estado.actualizar)


if __name__ == "__main__":
    unittest.main()
