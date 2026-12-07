"""Modo espera: muestra el estado en la terminal hasta oír dos aplausos."""
import math

from cara.app.console import Console
from cara.audio import AudioInput, ClapDetector
from cara.core.mathutil import clamp

SOURCE_NAMES = {"mic": "micrófono", "system": "audio del sistema"}
BAR_WIDTH = 14
FLOOR_DB = -60.0                 # nivel que corresponde a la barra vacía
LEVEL_FALL_DB = 3.0              # cuánto cae la barra de nivel en cada actualización
POLL_SECONDS = 0.05
SATURATED = (
    "⚠ El micrófono está saturado (ganancia demasiado alta): no podré distinguir los aplausos.\n"
    "  Baja la ganancia; ver el README, sección «Si el micrófono se ve saturado»."
)


def wait_for_claps(
    audio: AudioInput, source: str, sensitivity: float = 1.0, console: Console | None = None
) -> bool:
    """Escucha hasta detectar dos aplausos.

    Returns:
        ``True`` si se detectaron; ``False`` si el audio falló (el motivo se imprime).
    """
    console = console or Console()
    detector = ClapDetector(sensitivity)
    audio.listeners.append(detector.feed)
    try:
        console.line("Cara animada · en espera")
        console.line(f"  ▸ Fuente de audio: {SOURCE_NAMES.get(source, source)}")
        audio.start(source)
        return _listen(audio, detector, console)
    finally:
        audio.listeners.remove(detector.feed)


def _listen(audio: AudioInput, detector: ClapDetector, console: Console) -> bool:
    calibrated = warned = False
    shown_db = -90.0
    while not detector.done.wait(POLL_SECONDS):
        if audio.error:
            console.line(f"  ✗ Audio: {audio.error}")
            return False
        if detector.calibrating:
            console.live("  ▸ Calibrando el ruido de fondo…")
            continue
        if not calibrated:
            calibrated = True
            console.line("  ▸ Ruido de fondo calibrado")
            console.line("  ▸ Aplaude dos veces para mostrar la cara · Ctrl+C para salir")
        if audio.clipping > 0.5 and not warned:
            warned = True
            console.line(f"  {SATURATED}")
        shown_db = max(_to_db(detector.peak), shown_db - LEVEL_FALL_DB)      # el nivel cae suavemente
        limit = "imposible" if detector.threshold >= 1 else f"{_to_db(detector.threshold):.0f} dB"
        console.live(
            f"  nivel {_bar(shown_db)} {round(shown_db):4d} dB · aplauso > {limit}"
            f" · aplausos {detector.claps}/2"
        )
    console.line("  ✔ ¡Doble aplauso detectado! Mostrando la cara…")
    return True


def _to_db(peak: float) -> float:
    return 20 * math.log10(max(peak, 1e-5))


def _bar(db: float) -> str:
    filled = round(clamp((db - FLOOR_DB) / -FLOOR_DB) * BAR_WIDTH)
    return "█" * filled + "░" * (BAR_WIDTH - filled)
