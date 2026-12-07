"""Modelo de la cara: la pose actual, que se acerca a la expresión elegida, más su vida propia."""
import math
import time

from cara.core.behaviors import Blink, Gaze, Noise
from cara.core.expressions import EXPRESSIONS
from cara.core.features import SILENCE, AudioFeatures
from cara.core.mathutil import lerp
from cara.core.poses import Pose, blend


class FaceModel:
    """Estado dinámico de la cara. No dibuja nada ni conoce ningún dispositivo.

    Cada fotograma, :meth:`update` acerca la pose actual (`pose`) a la expresión elegida,
    avanza parpadeo, mirada y ruido, y suaviza el sonido recibido.

    Attributes:
        pose: pose actual, intermedia entre la anterior y la elegida.
        blink, gaze, noise: comportamientos vivos.
        time: segundos acumulados, para animaciones periódicas.
        listening: si el sonido que llega es real (la boca reacciona a él).
        spectrum: energía suavizada por banda de frecuencia.
        level: volumen suavizado; ``bass``: energía de graves suavizada.
    """

    EASE_RATE = 11.0           # qué tan rápido la pose alcanza la expresión elegida
    AUDIO_EASE_RATE = 40.0     # suavizado por fotograma del sonido recibido

    def __init__(self, expression: str = "neutral") -> None:
        self.target_name = expression
        self.pose: Pose = EXPRESSIONS[expression]
        self.blink = Blink()
        self.gaze = Gaze()
        self.noise = Noise()
        self.time = 0.0
        self.listening = False
        self.spectrum: list[float] = []
        self.level = 0.0
        self.bass = 0.0

    def set_expression(self, name: str) -> None:
        """Elige la expresión hacia la que se transforma la cara."""
        if name not in EXPRESSIONS:
            raise KeyError(f"expresión desconocida: {name!r}")
        self.target_name = name

    def update(self, dt: float, audio: AudioFeatures = SILENCE) -> None:
        """Avanza `dt` segundos, con el sonido `audio` de este instante."""
        now = time.time()
        self.time += dt
        self.pose = blend(self.pose, EXPRESSIONS[self.target_name], 1 - math.exp(-dt * self.EASE_RATE))
        self.blink.update(dt, now)
        self.gaze.update(dt, now)
        self.noise.update(dt, now, self.pose.shake)
        self._follow_audio(dt, audio)

    def _follow_audio(self, dt: float, audio: AudioFeatures) -> None:
        k = 1 - math.exp(-dt * self.AUDIO_EASE_RATE)
        self.listening = audio.active
        bands = list(audio.bands) if audio.active else [0.0] * len(self.spectrum)
        if len(bands) != len(self.spectrum):
            self.spectrum = [0.0] * len(bands)
        self.spectrum = [lerp(a, b, k) for a, b in zip(self.spectrum, bands, strict=True)]
        self.level = lerp(self.level, audio.level if audio.active else 0.0, k)
        self.bass = lerp(self.bass, audio.bass if audio.active else 0.0, k)
