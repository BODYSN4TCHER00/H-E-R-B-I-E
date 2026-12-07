"""Comportamientos "vivos" de la cara: parpadeo, mirada y ruido (temblor, picos y voz simulada)."""
import math
import random
import time

from cara.core.mathutil import Point, lerp
from cara.core.timers import Every

#: Nudos del patrón de picos que dibuja la onda de la boca de un extremo a otro.
SPIKE_KNOTS = 16


class Blink:
    """Parpadeo automático a intervalos irregulares."""

    DURATION = 0.18

    def __init__(self) -> None:
        self.enabled = True
        self._elapsed: float | None = None
        self._next = time.time() + random.uniform(1.5, 4)

    def update(self, dt: float, now: float) -> None:
        """Avanza el parpadeo `dt` segundos."""
        if not self.enabled:
            return
        if self._elapsed is None and now >= self._next:
            self._elapsed = 0.0
        if self._elapsed is not None:
            self._elapsed += dt
            if self._elapsed > self.DURATION:
                self._elapsed = None
                self._next = now + random.uniform(2, 6)

    @property
    def amount(self) -> float:
        """0 con el ojo abierto, 1 con el párpado cerrado del todo."""
        if self._elapsed is None:
            return 0.0
        return math.sin(math.pi * self._elapsed / self.DURATION)


class Gaze:
    """Desplazamiento suave de la mirada hacia puntos al azar."""

    def __init__(self) -> None:
        self.enabled = True
        self.position: Point = (0.0, 0.0)
        self._goal: Point = (0.0, 0.0)
        self._timer = Every(lambda: random.uniform(1.5, 4), delay=2)

    def update(self, dt: float, now: float) -> None:
        """Mueve la mirada hacia su destino; si está desactivada, vuelve al centro."""
        if self.enabled and self._timer.due(now):
            self._goal = (random.uniform(-7, 7), random.uniform(-4, 4))
        if not self.enabled:
            self._goal = (0.0, 0.0)
        k = 1 - math.exp(-dt * 6)
        self.position = (lerp(self.position[0], self._goal[0], k), lerp(self.position[1], self._goal[1], k))


class Noise:
    """Fuentes de variación: semilla del trazo a mano, temblor, picos de la onda y voz simulada."""

    def __init__(self) -> None:
        self.seed = 0
        self.jitter: Point = (0.0, 0.0)
        self.spikes: list[float] = [0.0] * SPIKE_KNOTS
        self.voice = 1.0
        self._voice_goal = 1.0
        self._seed_timer = Every(0.14)
        self._jitter_timer = Every(0.05)
        self._spikes_timer = Every(0.075)
        self._voice_timer = Every(lambda: random.uniform(0.1, 0.45))

    def update(self, dt: float, now: float, shake: float) -> None:
        """Renueva el ruido a sus ritmos propios; `shake` es la amplitud del temblor."""
        if self._seed_timer.due(now):                  # el trazo "tiembla" ~7 veces por segundo
            self.seed = random.randrange(1 << 30)
        if self._jitter_timer.due(now):                # temblor de toda la cara
            self.jitter = (random.uniform(-shake, shake), random.uniform(-shake, shake))
        if self._spikes_timer.due(now):                # picos alternados, de tamaño al azar
            self.spikes = [
                (1 if i % 2 else -1) * (random.uniform(0.3, 1) if random.random() > 0.15 else 0.1)
                for i in range(SPIKE_KNOTS)
            ]
        if self._voice_timer.due(now):                 # sílabas simuladas (solo sin audio real)
            self._voice_goal = random.choice((0.15, 0.55, 1.0, 1.0, 0.8))
        self.voice = lerp(self.voice, self._voice_goal, 1 - math.exp(-dt * 18))
