import subprocess
import unittest
from datetime import datetime
from unittest.mock import Mock, patch

from src.comandos import sistema


class ComandosSistemaTests(unittest.TestCase):
    def setUp(self):
        registro = patch.dict(sistema._procesos,
                              {n: [] for n in sistema._APLICACIONES}, clear=True)
        registro.start()
        self.addCleanup(registro.stop)
        lanzador = patch.object(sistema.subprocess, "Popen")
        self.popen = lanzador.start()
        self.addCleanup(lanzador.stop)
        self.popen.side_effect = lambda *a, **kw: Mock(poll=Mock(return_value=None))

    def test_hora(self):
        with patch.object(sistema, "datetime") as reloj:
            reloj.now.return_value = datetime(2026, 10, 30, 16, 5)
            for texto in ("qué hora es", "que hora es"):
                self.assertEqual(sistema.ejecutar_comando(texto), ("Son las 16:05.", True))
        self.popen.assert_not_called()

    def test_variantes_apertura_y_cierre(self):
        for nombre, (exe, descripcion) in sistema._APLICACIONES.items():
            for abrir in ("abre", "abrir"):
                for cerrar in ("cierra", "cerrar"):
                    for destino in (nombre, descripcion):
                        with self.subTest(abrir=abrir, cerrar=cerrar, destino=destino):
                            self.assertEqual(sistema.ejecutar_comando(f"{abrir} {destino}"),
                                             (f"Abriendo {descripcion}.", True))
                            self.popen.assert_called_with([exe])
                            proceso = sistema._procesos[nombre][-1]
                            self.assertEqual(sistema.ejecutar_comando(f"{cerrar} {destino}"),
                                             (f"Se ha cerrado {descripcion}.", True))
                            proceso.terminate.assert_called_once_with()
                            proceso.wait.assert_called_once_with(timeout=3)
                            self.assertEqual(sistema._procesos[nombre], [])

    def test_salir_del_asistente(self):
        for texto in ("cerrar pcondell", "cierra pcondell", "terminar pcondell",
                      "salir pcondell", "cerrar", "terminar", "salir"):
            with self.subTest(texto=texto):
                self.assertEqual(sistema.ejecutar_comando(texto), ("Hasta luego.", False))
        self.popen.assert_not_called()

    def test_normalizacion(self):
        sistema.ejecutar_comando(" PCONDELL,  ABRE la calculadora! ")
        self.popen.assert_called_once_with(["calc.exe"])
        self.assertEqual(sistema.ejecutar_comando("PCONDELL, cerrar PCONDELL."),
                         ("Hasta luego.", False))

    def test_no_cierra_aplicaciones_ajenas(self):
        for nombre in sistema._APLICACIONES:
            respuesta, continuar = sistema.ejecutar_comando(f"cerrar {nombre}")
            self.assertIn("No tengo un proceso propio", respuesta)
            self.assertTrue(continuar)
        self.popen.assert_not_called()

    def test_no_sigue_lanzadores_terminados(self):
        sistema.ejecutar_comando("abrir calculadora")
        proceso = sistema._procesos["calculadora"][0]
        proceso.poll.return_value = 0
        respuesta, continuar = sistema.ejecutar_comando("cerrar calculadora")
        self.assertIn("No tengo un proceso propio", respuesta)
        self.assertTrue(continuar)
        proceso.terminate.assert_not_called()
        self.assertEqual(self.popen.call_count, 1)

    def test_cierre_no_afecta_otra_aplicacion(self):
        sistema.ejecutar_comando("abrir calculadora")
        calculadora = sistema._procesos["calculadora"][0]
        sistema.ejecutar_comando("abrir bloc de notas")
        bloc = sistema._procesos["bloc de notas"][0]
        sistema.ejecutar_comando("cerrar calculadora")
        calculadora.terminate.assert_called_once_with()
        bloc.terminate.assert_not_called()

    def test_multiples_instancias_propias(self):
        sistema.ejecutar_comando("abrir calculadora")
        sistema.ejecutar_comando("abrir calculadora")
        procesos = list(sistema._procesos["calculadora"])
        sistema.ejecutar_comando("cerrar calculadora")
        for proceso in procesos:
            proceso.terminate.assert_called_once_with()

    def test_error_apertura(self):
        self.popen.side_effect = OSError("No disponible")
        self.assertEqual(sistema.ejecutar_comando("abrir calculadora"),
                         ("No pude abrir la calculadora.", True))
        self.assertEqual(sistema._procesos["calculadora"], [])

    def test_error_cierre_permite_reintentar(self):
        sistema.ejecutar_comando("abrir calculadora")
        proceso = sistema._procesos["calculadora"][0]
        proceso.terminate.side_effect = PermissionError("Acceso denegado")
        respuesta, continuar = sistema.ejecutar_comando("cerrar calculadora")
        self.assertIn("No pude confirmar", respuesta)
        self.assertTrue(continuar)
        self.assertEqual(sistema._procesos["calculadora"], [proceso])

    def test_espera_cierre_limitada(self):
        sistema.ejecutar_comando("abrir calculadora")
        proceso = sistema._procesos["calculadora"][0]
        proceso.wait.side_effect = subprocess.TimeoutExpired("calc.exe", 3)
        respuesta, continuar = sistema.ejecutar_comando("cerrar calculadora")
        self.assertIn("No pude confirmar", respuesta)
        self.assertTrue(continuar)
        self.assertEqual(sistema._procesos["calculadora"], [proceso])

    def test_frases_ambiguas_no_producen_acciones(self):
        for texto in ("", "no cerrar calculadora", "cerrar navegador", "salir calculadora",
                      "abre calculadora y cerrar pcondell", "reabre calculadora"):
            with self.subTest(texto=texto):
                self.assertEqual(sistema.ejecutar_comando(texto), (None, True))
        self.popen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
