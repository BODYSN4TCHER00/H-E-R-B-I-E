"""Dobles de prueba compartidos."""
import threading
import time

import numpy as np

from cara.audio.config import HOP, SAMPLE_RATE
from cara.core.features import AudioFeatures


class FakeAudio:
    """Sustituto de ``AudioInput`` sin dispositivos: puede reproducir una señal sintética a ritmo real."""

    def __init__(self, signal=None, error="", clipping=0.0, running=False):
        self.signal = signal
        self.error = error
        self.clipping = clipping
        self.running = running
        self.source = "mic"
        self.listeners = []
        self.calls = []
        self.bands = ()

    def start(self, source=None):
        self.source = source or self.source
        self.calls.append(("start", self.source))
        self.running = not self.error
        if self.signal is not None:
            threading.Thread(target=self._play, daemon=True).start()

    def stop(self):
        self.calls.append(("stop",))
        self.running = False

    def reset(self):
        self.calls.append(("reset",))

    def features(self):
        return AudioFeatures(self.bands, 0.5, 0.5, self.running)

    def _play(self):
        for k in range(0, len(self.signal) - HOP, HOP):
            for listener in tuple(self.listeners):
                listener(self.signal[k:k + HOP])
            time.sleep(HOP / SAMPLE_RATE)


def two_claps(first=1.2, second=1.6, seconds=3.0, seed=5):
    """Señal sintética: ruido de fondo y dos aplausos (ráfagas de ruido que decaen en ~15 ms)."""
    rng = np.random.default_rng(seed)
    signal = rng.normal(0, 0.002, int(seconds * SAMPLE_RATE))
    t = np.arange(int(0.3 * SAMPLE_RATE)) / SAMPLE_RATE
    for at in (first, second):
        i = int(at * SAMPLE_RATE)
        signal[i:i + len(t)] += 0.5 * rng.normal(0, 1, len(t)) * np.exp(-t / 0.015)
    return signal
