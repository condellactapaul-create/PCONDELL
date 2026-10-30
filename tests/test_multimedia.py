import unittest
from unittest.mock import Mock, patch

from src.comandos import multimedia
from src.comandos.sistema import ejecutar_comando
from src.voz.activacion import ActivacionVoz, SALUDO


class MultimediaTests(unittest.TestCase):
    def setUp(self):
        inicio = patch.object(multimedia.os, "startfile")
        self.inicio = inicio.start()
        self.addCleanup(inicio.stop)
        control = patch.object(multimedia, "_enviar_control")
        self.control = control.start()
        self.addCleanup(control.stop)

    def test_abrir_spotify_por_protocolo(self):
        for frase in ("abre Spotify", "abrir spotify", " PCONDELL, abre Spotify! "):
            with self.subTest(frase=frase):
                respuesta, continuar = ejecutar_comando(frase)
                self.assertIn("Solicitud de abrir Spotify", respuesta)
                self.assertTrue(continuar)
                self.inicio.assert_called_with("spotify:")
        self.control.assert_not_called()

    def test_spotify_no_instalado(self):
        self.inicio.side_effect = OSError("Sin asociación")
        respuesta, continuar = ejecutar_comando("abre spotify")
        self.assertIn("No pude abrir Spotify", respuesta)
        self.assertTrue(continuar)

    def test_controles_solicitados(self):
        casos = {
            "pon música": 46, "reproduce música": 46, "pausa la música": 47,
            "siguiente canción": 11, "cambia de canción": 11, "canción anterior": 12,
            "sube el volumen": 10, "subir volumen": 10, "aumenta el volumen": 10,
            "baja el volumen": 9, "bajar volumen": 9, "reduce el volumen": 9,
            "PCONDELL, siguiente cancion!": 11,
        }
        for frase, codigo in casos.items():
            with self.subTest(frase=frase):
                respuesta, continuar = ejecutar_comando(frase)
                self.assertIn("enviada a Windows", respuesta)
                self.assertTrue(continuar)
                self.control.assert_called_with(codigo)
        self.inicio.assert_not_called()

    def test_pausa_y_reproduccion_no_alternan(self):
        for frase in ("pausa la música", "pausa la música", "pon música", "pon música"):
            ejecutar_comando(frase)
        self.assertEqual([c.args[0] for c in self.control.call_args_list], [47, 47, 46, 46])

    def test_error_del_control_no_finaliza(self):
        self.control.side_effect = OSError("Tiempo agotado")
        respuesta, continuar = ejecutar_comando("siguiente canción")
        self.assertIn("No pude enviar", respuesta)
        self.assertTrue(continuar)

    def test_frases_desconocidas_no_hacen_nada(self):
        for frase in ("no abre spotify", "no pausa la música", "cierra spotify",
                      "reproduce música y cierra calculadora", "sube el volumen a cien"):
            with self.subTest(frase=frase):
                self.assertEqual(ejecutar_comando(frase), (None, True))
        self.control.assert_not_called()
        self.inicio.assert_not_called()

    def test_multimedia_exige_activacion(self):
        estado = ActivacionVoz(ejecutar_comando)
        self.assertEqual(estado.procesar("pon música"), (None, True))
        self.control.assert_not_called()
        self.assertEqual(estado.procesar("con del"), (SALUDO, True))
        respuesta, continuar = estado.procesar("pon música")
        self.assertIsNotNone(respuesta)
        self.assertTrue(continuar)
        self.control.assert_called_once_with(46)
        self.assertFalse(estado.esperando_activacion)
        estado.procesar("siguiente canción")
        self.assertEqual([c.args[0] for c in self.control.call_args_list], [46, 11])


class MensajeWindowsTests(unittest.TestCase):
    def test_envio_al_shell_con_limite_y_codigo_correcto(self):
        user32 = Mock()
        user32.GetShellWindow.return_value = 123
        user32.SendMessageTimeoutW.return_value = 1
        with patch.object(multimedia, "_obtener_user32", return_value=user32):
            multimedia._enviar_control(47)
        args = user32.SendMessageTimeoutW.call_args.args
        self.assertEqual(args[:6], (123, 0x0319, 123, 47 << 16, 0x0002, 1000))

    def test_no_hay_shell(self):
        user32 = Mock()
        user32.GetShellWindow.return_value = 0
        with patch.object(multimedia, "_obtener_user32", return_value=user32):
            with self.assertRaises(OSError):
                multimedia._enviar_control(46)
        user32.SendMessageTimeoutW.assert_not_called()

    def test_envio_fallido(self):
        user32 = Mock()
        user32.GetShellWindow.return_value = 123
        user32.SendMessageTimeoutW.return_value = 0
        with patch.object(multimedia, "_obtener_user32", return_value=user32):
            with self.assertRaises(OSError):
                multimedia._enviar_control(11)

    def test_firmas_windows_sin_emitir_mensajes(self):
        user32 = Mock()
        with patch.object(multimedia.ctypes, "WinDLL", return_value=user32) as cargar:
            self.assertIs(multimedia._obtener_user32(), user32)
        cargar.assert_called_once_with("user32", use_last_error=True)
        self.assertEqual(len(user32.SendMessageTimeoutW.argtypes), 7)
        user32.GetShellWindow.assert_not_called()
        user32.SendMessageTimeoutW.assert_not_called()


if __name__ == "__main__":
    unittest.main()
