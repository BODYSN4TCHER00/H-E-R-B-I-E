"""Arranque: espera los dos aplausos, muestra la cara y vuelve a esperar al cerrarla."""
from cara.app.controller import FaceController
from cara.app.wake import wait_for_claps
from cara.app.window import FaceWindow
from cara.audio import AudioInput
from cara.settings import Settings


def launch(settings: Settings) -> int:
    """Ejecuta el programa hasta que el usuario lo termina.

    Returns:
        Código de salida: 0 si terminó con normalidad; 1 si no pudo escuchar los aplausos.
    """
    audio = AudioInput()
    try:
        while True:
            if settings.wait_for_claps and not wait_for_claps(audio, settings.source, settings.clap_sensitivity):
                print("  Puedes mostrar la cara sin aplausos con:  ./face.py --now")
                return 1
            FaceWindow(FaceController(settings, audio)).run()
            if not settings.wait_for_claps:
                return 0
            print("Ventana cerrada. Vuelvo a esperar los aplausos.\n")
    except KeyboardInterrupt:
        print()
        return 0
    finally:
        audio.stop()
        print("Hasta luego.")
