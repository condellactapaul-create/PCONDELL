
from pathlib import Path

from src.voz.sintesis import hablar
from src.voz.activacion import ActivacionVoz
from src.comandos.sistema import ejecutar_comando


def atender(asistente):
    """Conecta el estado de activación con la escucha y la respuesta hablada."""
    activacion = ActivacionVoz(ejecutar_comando)
    print("PCONDELL: esperando activación.")
    escucha = asistente.escuchar(al_esperar=activacion.actualizar)
    try:
        for frase in escucha:
            print("Tú:", frase)
            respuesta, continuar = activacion.procesar(frase)
            if respuesta is not None:
                with asistente.silenciar():
                    hablar(respuesta)
            if not continuar:
                break
    finally:
        escucha.close()


def main():
    try:
        _iniciar()
    except KeyboardInterrupt:
        print("\nPCONDELL se ha detenido.")
    except Exception as error:
        print("Error durante la ejecución:", error)
    finally:
        print("Finalizando PCONDELL...")


def _iniciar():
    from src.voz.reconocimiento import ReconocimientoVoz

    print("=" * 40)
    print("       PCONDELL - ASISTENTE IA")
    print("=" * 40)

    # Ubicación del modelo Vosk
    ruta_modelo = (
        Path(__file__).resolve().parent.parent
        / "vosk-model-small-es-0.42"
    )

    # Verificar que exista el modelo
    if not ruta_modelo.is_dir():
        print("Error: no se encontró el modelo Vosk.")
        return

    # Inicializar el reconocimiento de voz
    asistente = ReconocimientoVoz(
        ruta_modelo=str(ruta_modelo),
        microfono=1,
        frecuencia=16000
    )

    # Saludo inicial
    hablar("PCONDELL está listo para ayudarte.")

    print("Di PCONDELL (o con del) y espera el saludo antes de dar una orden.")
    print("Puedes dar varias órdenes; vuelve a esperar el nombre tras 20 segundos de inactividad.")
    print("Di PCONDELL, descansa para desactivar la escucha de órdenes.")
    print("Puedes decir:")
    print("- Qué hora es")
    print("- Abrir calculadora")
    print("- Abrir bloc de notas")
    print("- Abre Spotify / pon música / pausa la música")
    print("- Siguiente canción / canción anterior")
    print("- Sube el volumen / baja el volumen")
    print("- Cerrar")

    atender(asistente)


if __name__ == "__main__":
    main()
