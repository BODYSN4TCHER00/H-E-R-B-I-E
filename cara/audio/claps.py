"""Detector de doble aplauso: dos golpes secos y agudos separados por menos de un segundo."""
import math
import threading
import time
from collections.abc import Callable

import numpy as np
from numpy.typing import NDArray


class ClapDetector:
    """Recibe trozos de audio con :meth:`feed`; `done` se activa al oír dos aplausos.

    Un aplauso es un golpe que (1) supera varias veces el ruido de fondo, (2) llega de
    golpe, sin que el sonido ya viniera subiendo, y (3) es "chasqueante": tiene mucho
    contenido agudo, a diferencia de un golpe sordo o de la voz. El ruido de fondo se
    aprende solo.

    Args:
        sensitivity: más de 1 detecta aplausos más suaves; menos de 1, solo los fuertes.
        clock: fuente de tiempo en segundos; se puede sustituir en pruebas.

    Attributes:
        done: evento que se activa al detectar el segundo aplauso.
        peak: pico del último trozo recibido (0..1).
        background: estimación del pico del ruido de fondo.
    """

    RATIO = 5.0                 # el aplauso debe superar 5 veces el ruido de fondo
    MIN_PEAK = 0.02             # y un volumen mínimo absoluto (1.0 = máximo posible)
    JUMP = 3.0                  # y llegar de golpe: 3 veces el pico del instante anterior
    SHARPNESS = 0.35            # contenido agudo mínimo (golpe sordo ~0.05, aplauso ~1)
    REFRACTORY = 0.15           # s: lo que suene justo tras un golpe es el mismo aplauso
    MAX_GAP = 1.0               # s máximos entre el primer y el segundo aplauso
    CALIBRATION_FRAMES = 40     # ~0.6 s iniciales para aprender el ruido de fondo

    def __init__(self, sensitivity: float = 1.0, clock: Callable[[], float] = time.monotonic) -> None:
        self.ratio = self.RATIO / sensitivity
        self._clock = clock
        self.done = threading.Event()
        self.reset()

    def reset(self) -> None:
        """Vuelve al estado inicial: sin aplausos contados y recalibrando el fondo."""
        self.done.clear()
        self.background = 0.01
        self.peak = 0.0
        self._previous_peak = 0.0
        self._frames = 0
        self._last_onset = -1e9
        self._first_clap: float | None = None

    @property
    def threshold(self) -> float:
        """Volumen (pico, 0..1) que debe superar un golpe para contar como aplauso."""
        return max(self.background * self.ratio, self.MIN_PEAK)

    @property
    def calibrating(self) -> bool:
        """``True`` mientras aprende el ruido de fondo y aún no acepta aplausos."""
        return self._frames < self.CALIBRATION_FRAMES

    @property
    def claps(self) -> int:
        """Aplausos contados hasta ahora (0, 1 o 2); el primero caduca si tardas demasiado."""
        if self.done.is_set():
            return 2
        fresh = self._first_clap is not None and self._clock() - self._first_clap <= self.MAX_GAP
        return 1 if fresh else 0

    def feed(self, chunk: NDArray[np.float64], now: float | None = None) -> None:
        """Procesa un trozo de audio (muestras en [-1, 1]); `now` permite simular el tiempo."""
        now = self._clock() if now is None else now
        peak = float(np.max(np.abs(chunk)))
        self.peak = peak
        self._frames += 1
        threshold = self.threshold
        if (
            not self.calibrating
            and peak > threshold
            and peak > self.JUMP * self._previous_peak
            and now - self._last_onset > self.REFRACTORY
            and self._sharpness(chunk) >= self.SHARPNESS
        ):
            self._register(now)
        # El fondo sigue al sonido, pero sin dejarse arrastrar por el golpe: baja rápido, sube despacio.
        follow = peak if self.calibrating else min(peak, threshold)
        self.background += (follow - self.background) * (0.15 if follow < self.background else 0.02)
        self._previous_peak = peak

    @staticmethod
    def _sharpness(chunk: NDArray[np.float64]) -> float:
        """Cociente entre la energía de la señal derivada y la de la señal (alto = agudo)."""
        rms = math.sqrt(float(np.mean(chunk**2))) + 1e-9
        return math.sqrt(float(np.mean(np.diff(chunk) ** 2))) / rms

    def _register(self, now: float) -> None:
        self._last_onset = now
        if self._first_clap is not None and now - self._first_clap <= self.MAX_GAP:
            self.done.set()
        else:
            self._first_clap = now
