"""Análisis de frecuencias: reduce el sonido a bandas de 0 a 1, de graves a agudos."""
import numpy as np
from numpy.typing import NDArray

from cara.audio.config import (
    BANDS,
    CALIBRATION_S,
    FLOOR_RISE_DB_PER_S,
    FREQ_MAX,
    FREQ_MIN,
    GATE_DB,
    HOP,
    RANGE_DB,
    SAMPLE_RATE,
    WINDOW,
)
from cara.core.mathutil import lerp

Samples = NDArray[np.float64]

SILENCE_DB = -90.0              # el silencio digital no cuenta como "muy bajo"
CLIP_PEAK = 0.98                # por encima de este pico la señal se considera saturada


class SpectrumAnalyzer:
    """Mide la energía por banda respecto a su propio ruido de fondo.

    El ruido de fondo se aprende solo: el primer segundo cuenta como silencio y después
    baja deprisa y sube despacio. Así el silencio queda quieto sin ajustar volúmenes.

    Attributes:
        bands: energía suavizada por banda, de 0 a 1.
        level: volumen general, de 0 a 1.
        bass: energía de los graves, de 0 a 1.
        clipping: 0..1, qué tan seguido la señal llega recortada (saturada).
    """

    def __init__(self) -> None:
        edges = np.geomspace(FREQ_MIN, FREQ_MAX, BANDS + 1)
        freqs = np.fft.rfftfreq(WINDOW, 1 / SAMPLE_RATE)
        self._slices: list[tuple[int, int]] = []
        for low, high in zip(edges[:-1], edges[1:], strict=True):
            start = int(np.searchsorted(freqs, low))
            self._slices.append((start, max(start + 1, int(np.searchsorted(freqs, high)))))
        self._window = np.hanning(WINDOW)
        self.reset()

    def reset(self) -> None:
        """Olvida lo aprendido y vuelve a calibrar el ruido de fondo."""
        self._floor: NDArray[np.float64] | None = None
        self._frames = 0
        self._smoothed = np.zeros(BANDS)
        self.bands: list[float] = [0.0] * BANDS
        self.level = 0.0
        self.bass = 0.0
        self.clipping = 0.0

    def process(self, window: Samples) -> None:
        """Analiza `window` (las últimas ``WINDOW`` muestras, en [-1, 1]; las `HOP` finales son nuevas)."""
        self._frames += 1
        if self._frames < WINDOW // HOP:                 # el búfer aún no está lleno
            return
        peak = float(np.max(np.abs(window[-HOP:])))
        self.clipping = lerp(self.clipping, 1.0 if peak > CLIP_PEAK else 0.0, 0.02)

        spectrum = np.abs(np.fft.rfft(window * self._window)) / (WINDOW / 4)
        db = np.array([20 * np.log10(spectrum[a:b].max() + 1e-7) for a, b in self._slices])
        db = np.maximum(db, SILENCE_DB)
        floor = self._track_floor(db)

        target = np.clip((db - floor - GATE_DB) / RANGE_DB, 0, 1)
        rate = np.where(target > self._smoothed, 0.65, 0.14)   # ataque rápido, caída lenta
        self._smoothed = self._smoothed + (target - self._smoothed) * rate
        self.bands = self._smoothed.tolist()
        self.level = float(np.clip(self._smoothed[: BANDS * 2 // 3].mean() * 2.0, 0, 1))
        self.bass = float(np.clip(self._smoothed[:5].mean() * 1.6, 0, 1))

    def _track_floor(self, db: NDArray[np.float64]) -> NDArray[np.float64]:
        """Actualiza y devuelve el ruido de fondo estimado por banda, en dB."""
        dt = HOP / SAMPLE_RATE
        floor = db.copy() if self._floor is None else self._floor
        if self._frames < WINDOW // HOP + int(CALIBRATION_S / dt):
            floor = floor + (db - floor) * 0.2           # calibrando: sigue el ruido en ambos sentidos
        else:
            floor = np.where(db < floor, floor + (db - floor) * 0.25, floor + FLOOR_RISE_DB_PER_S * dt)
        self._floor = floor
        return floor
