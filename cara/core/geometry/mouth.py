"""Línea-boca: une los ojos y cambia de forma con la expresión, el reposo y el sonido."""
import math
import random

from cara.core.behaviors import SPIKE_KNOTS
from cara.core.geometry.eyes import EyeGeometry
from cara.core.mathutil import Point, clamp, sample, smoothstep
from cara.core.model import FaceModel

MIN_LENGTH = 0.03          # por debajo de esta fracción la boca no se dibuja
MIN_EFFECT = 0.05          # amplitudes menores que esto se ignoran
EDGE_FLAT = 0.18           # fracción de cada extremo donde la línea queda plana junto al ojo
BREATH_RATE = 1.7          # rad/s de la "respiración" de la forma
TREMOR = 0.35              # amplitud del temblor de mano, en unidades del panel
ZIGZAG_TEETH = 6


def mouth_line(model: FaceModel, left: EyeGeometry, right: EyeGeometry, samples: int = 60) -> list[Point] | None:
    """Puntos de la boca entre los ojos `left` y `right`, o ``None`` si no se ve."""
    mouth = model.pose.mouth
    length = clamp(mouth.length)
    if length < MIN_LENGTH:
        return None
    (ax, ay), (bx, by) = _attach(left, mouth.attach_y), _attach(right, mouth.attach_y)
    mid_x, mid_y, half = (ax + bx) / 2, (ay + by) / 2, (bx - ax) / 2

    # Sin sonido real, "habla" una onda simulada; con sonido real, reacciona a su espectro.
    voice = 0.0 if model.listening else mouth.voice_amp * model.noise.voice
    react = mouth.reactivity if model.listening else 0.0
    breathe = 1 + 0.10 * math.sin(model.time * BREATH_RATE)
    tremor = random.Random(model.noise.seed)           # temblor de mano, como el de los ojos

    line: list[Point] = []
    for i in range(samples + 1):
        u = -1 + 2 * i / samples
        envelope = smoothstep(0.0, EDGE_FLAT, 1 - abs(u))
        y = mid_y + (by - ay) / 2 * u
        y += (mouth.dip * (1 - abs(u)) + mouth.curve * (1 - u * u)) * breathe
        y += mouth.idle_motion * (_idle_wave(u, model.time, envelope) + envelope * tremor.uniform(-TREMOR, TREMOR))
        if voice > MIN_EFFECT or react > MIN_EFFECT:
            spike = sample(model.noise.spikes, (u + 1) / 2 * (SPIKE_KNOTS - 1))
            y += voice * envelope * spike
            if react > MIN_EFFECT and model.spectrum:  # graves al centro, agudos hacia los ojos
                y += react * envelope * spike * sample(model.spectrum, abs(u) ** 0.85 * (len(model.spectrum) - 1))
        if mouth.zigzag > MIN_EFFECT:
            phase = (u + 1) / 2 * ZIGZAG_TEETH
            y += mouth.zigzag * envelope * (abs(phase - round(phase)) * 4 - 1)
        line.append((mid_x + u * half * length, y))
    return line


def _attach(eye: EyeGeometry, attach_y: float) -> Point:
    """Punto del borde interior del ojo donde nace la línea."""
    dy = clamp(attach_y, -0.9 * eye.ry, 0.9 * eye.ry)
    dx = eye.rx * math.sqrt(max(0.0, 1 - (dy / eye.ry) ** 2)) if eye.ry > 0.5 else eye.rx
    return eye.cx + eye.inner * dx, eye.cy + dy


def _idle_wave(u: float, t: float, envelope: float) -> float:
    """Dos ondas lentas que viajan por la línea para que nunca esté quieta."""
    return envelope * (
        1.5 * math.sin(2 * math.pi * (1.3 * u - 0.55 * t))
        + 0.8 * math.sin(2 * math.pi * (2.9 * u + 0.8 * t + 0.3))
    )
