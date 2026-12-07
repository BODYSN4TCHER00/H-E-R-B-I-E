"""Controlador de la sesión: qué expresión se muestra y cómo se enlaza con el audio.

No usa pygame, así que se puede probar sin ventana. La ventana le traduce el teclado.
"""
import time
from collections.abc import Callable

from cara.audio import AudioInput
from cara.core.expressions import EXPRESSION_NAMES
from cara.core.model import FaceModel
from cara.settings import Settings

CLIP_WARNING = (
    "Aviso: la señal de entrada está saturada (recortada); baja la ganancia del micrófono "
    "para que la boca distinga bien las frecuencias."
)
SOURCE_LABELS = {"mic": "micrófono", "system": "audio del sistema"}


class FaceController:
    """Mantiene el modelo de la cara y reacciona a las acciones del usuario.

    Args:
        settings: opciones de la ejecución.
        audio: entrada de audio ya creada (el controlador no la detiene).
        notify: función que recibe los avisos para el usuario (por defecto ``print``).
    """

    def __init__(self, settings: Settings, audio: AudioInput, notify: Callable[[str], None] = print) -> None:
        self.settings = settings
        self.audio = audio
        self.model = FaceModel(settings.expression)
        self.model.gaze.enabled = not settings.calm_gaze
        self.index = EXPRESSION_NAMES.index(settings.expression)
        self.auto_cycle = settings.auto_cycle
        self._notify = notify
        self._next_cycle = time.time() + settings.cycle_seconds
        self._notified: set[str] = set()

    @property
    def title(self) -> str:
        """Título de la ventana: expresión actual y, si escucha, de dónde."""
        title = f"Cara · {EXPRESSION_NAMES[self.index]}"
        if self.audio.running:
            title += f" · escuchando ({SOURCE_LABELS.get(self.audio.source, self.audio.source)})"
        return title

    def start(self) -> None:
        """Prepara el audio según los ajustes (si ya se está escuchando, no hace nada)."""
        if self.settings.listen and not self.audio.running:
            self.audio.start(self.settings.source)

    # ── Acciones del usuario ────────────────────────────────────────────────
    def select(self, index: int) -> None:
        """Muestra la expresión número `index` (da la vuelta al llegar al final)."""
        self.index = index % len(EXPRESSION_NAMES)
        self.model.set_expression(EXPRESSION_NAMES[self.index])

    def step(self, delta: int) -> None:
        """Pasa a la expresión siguiente (`delta` = 1) o anterior (`delta` = -1)."""
        self.select(self.index + delta)

    def toggle_listening(self) -> None:
        """Activa o desactiva la escucha."""
        if self.audio.running:
            self.audio.stop()
        else:
            self.audio.start()

    def toggle_source(self) -> None:
        """Cambia entre micrófono y audio del sistema, y empieza a escuchar."""
        self.audio.start("system" if self.audio.source == "mic" else "mic")

    def toggle_auto_cycle(self) -> None:
        """Activa o desactiva el cambio automático de expresión."""
        self.auto_cycle = not self.auto_cycle
        self._next_cycle = time.time() + self.settings.cycle_seconds

    def toggle_random_gaze(self) -> None:
        """Activa o desactiva el movimiento aleatorio de la mirada."""
        self.model.gaze.enabled = not self.model.gaze.enabled

    def recalibrate_audio(self) -> None:
        """Vuelve a aprender el ruido de fondo."""
        self.audio.reset()

    # ── Fotograma ───────────────────────────────────────────────────────────
    def tick(self, dt: float) -> None:
        """Avanza `dt` segundos: ciclo automático, avisos de audio y animación."""
        if self.auto_cycle and time.time() >= self._next_cycle:
            self.step(1)
            self._next_cycle = time.time() + self.settings.cycle_seconds
        self._check_audio()
        self.model.update(dt, self.audio.features())

    def _check_audio(self) -> None:
        if self.audio.error:
            self._notify_once(self.audio.error, f"Audio: {self.audio.error}")
        if self.audio.running and self.audio.clipping > 0.5:
            self._notify_once("clipping", CLIP_WARNING)

    def _notify_once(self, key: str, message: str) -> None:
        if key not in self._notified:
            self._notified.add(key)
            self._notify(message)
