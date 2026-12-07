"""Entrada de audio: une la captura con el analizador y reparte el sonido a quien lo necesite."""
import numpy as np

from cara.audio.analyzer import SpectrumAnalyzer
from cara.audio.capture import ChunkHandler, ParecCapture
from cara.audio.config import HOP, WINDOW
from cara.core.features import AudioFeatures


class AudioInput:
    """Fachada del paquete: escucha una fuente y ofrece sus características a la cara.

    * :meth:`features` entrega el análisis de frecuencias en el formato del dominio.
    * `listeners` recibe cada trozo de audio crudo (p. ej. el detector de aplausos).

    Attributes:
        source: fuente actual (``"mic"``, ``"system"`` o un nombre de pactl).
        listeners: funciones que se llaman con cada trozo de audio; se ejecutan en el hilo de captura.
    """

    def __init__(self) -> None:
        self.source = "mic"
        self.listeners: list[ChunkHandler] = []
        self._analyzer = SpectrumAnalyzer()
        self._capture = ParecCapture(self._on_chunk)
        self._window = np.zeros(WINDOW)

    @property
    def running(self) -> bool:
        """``True`` si está capturando sin errores."""
        return self._capture.alive

    @property
    def error(self) -> str:
        """Descripción del último error de captura, o cadena vacía."""
        return self._capture.error

    @property
    def clipping(self) -> float:
        """0..1: qué tan seguido la señal llega saturada (el micrófono tiene demasiada ganancia)."""
        return self._analyzer.clipping

    def start(self, source: str | None = None) -> None:
        """Empieza a escuchar `source` (o la última usada) y recalibra el ruido de fondo."""
        self.source = source or self.source
        self.reset()
        self._capture.start(self.source)

    def stop(self) -> None:
        """Deja de escuchar."""
        self._capture.stop()

    def reset(self) -> None:
        """Vuelve a aprender el ruido de fondo."""
        self._analyzer.reset()
        self._window = np.zeros(WINDOW)

    def features(self) -> AudioFeatures:
        """Características del sonido en este instante."""
        analyzer = self._analyzer
        return AudioFeatures(tuple(analyzer.bands), analyzer.level, analyzer.bass, self.running)

    def _on_chunk(self, chunk: np.ndarray) -> None:
        self._window = np.roll(self._window, -HOP)
        self._window[-HOP:] = chunk
        for listener in tuple(self.listeners):
            listener(chunk)
        self._analyzer.process(self._window)
