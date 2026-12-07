"""Captura de audio con `parec` (PipeWire/PulseAudio) en un hilo propio."""
import subprocess
import threading
from collections.abc import Callable

import numpy as np
from numpy.typing import NDArray

from cara.audio.config import HOP, SAMPLE_RATE, SOURCES

ChunkHandler = Callable[[NDArray[np.float64]], None]


class ParecCapture:
    """Lanza `parec` y entrega trozos de ``HOP`` muestras (en [-1, 1]) a `on_chunk`.

    El callback se ejecuta en el hilo de captura. Si la captura falla, `error` explica por qué.
    """

    def __init__(self, on_chunk: ChunkHandler) -> None:
        self._on_chunk = on_chunk
        self._proc: subprocess.Popen[bytes] | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self.error = ""

    @property
    def alive(self) -> bool:
        """``True`` mientras el hilo de captura sigue funcionando sin errores."""
        return self._thread is not None and self._thread.is_alive() and not self.error

    def start(self, source: str) -> None:
        """Empieza a capturar de `source`: ``"mic"``, ``"system"`` o un nombre de fuente de pactl."""
        self.stop()
        self.error = ""
        command = [
            "parec", "-d", SOURCES.get(source, source), "--format=s16le",
            f"--rate={SAMPLE_RATE}", "--channels=1", "--latency-msec=20",
        ]
        try:
            self._proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError as exc:
            self.error = f"no pude lanzar parec: {exc}"
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, args=(self._proc,), daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Detiene la captura (no hace nada si no estaba activa)."""
        self._stop.set()
        if self._proc:
            self._proc.kill()
            self._proc = None
        self._thread = None

    def _run(self, proc: subprocess.Popen[bytes]) -> None:
        assert proc.stdout is not None
        size = HOP * 2                                   # 2 bytes por muestra
        while not self._stop.is_set():
            data = proc.stdout.read(size)
            if len(data) < size:
                if not self._stop.is_set():
                    self.error = "la captura de audio se cerró"
                return
            self._on_chunk(np.frombuffer(data, dtype="<i2") / 32768)
