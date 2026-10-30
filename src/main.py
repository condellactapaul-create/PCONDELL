
from pathlib import Path

from src.voz.reconocimiento import ReconocimientoVoz
from src.voz.sintesis import hablar
from src.comandos.sistema import ejecutar_comando


def main():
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

    print("Escuchando comandos...")
    print("Puedes decir:")
    print("- Qué hora es")
    print("- Abrir calculadora")
    print("- Abrir bloc de notas")
    print("- Cerrar")

    try:
        # Escuchar continuamente
        for frase in asistente.escuchar():

            print("Tú:", frase)

            # Procesar el comando reconocido
            respuesta, continuar = ejecutar_comando(frase)

            # Ignorar comandos desconocidos
            if respuesta is None:
                print("Comando no reconocido:", frase)
                continue

            # Responder mediante voz
            hablar(respuesta)

            # Limpiar audio pendiente y reiniciar Vosk
            asistente.reiniciar()

            # Finalizar cuando el usuario lo solicite
            if not continuar:
                break

    except KeyboardInterrupt:
        print("\nPCONDELL se ha detenido.")

    except Exception as error:
        print("Error durante la ejecución:", error)

    finally:
        print("Finalizando PCONDELL...")


if __name__ == "__main__":
    main()
