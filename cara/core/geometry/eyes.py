"""Contorno de los ojos: un polígono que depende de la pose, la mirada, el parpadeo y el sonido."""
import math
from dataclasses import dataclass

from cara.core.layout import EYE_RADIUS, Side
from cara.core.mathutil import Point, clamp
from cara.core.model import FaceModel

BLINK_CLOSE = 0.93         # cuánto se cierra el ojo en lo más profundo del parpadeo
MIN_OPENNESS = 0.07        # un ojo cerrado sigue siendo una raya fina
LEVEL_PULSE = 0.07         # cuánto "late" el ojo con el volumen
BASS_LIFT = 2.4            # cuánto sube el ojo con los graves, en unidades del panel


@dataclass(frozen=True, slots=True)
class EyeGeometry:
    """Centro y radios de un ojo ya colocado en el panel.

    Attributes:
        cx, cy: centro.
        rx, ry: radios horizontal y vertical.
        inner: +1 si la nariz queda hacia +x (ojo izquierdo), -1 en el derecho.
    """

    cx: float
    cy: float
    rx: float
    ry: float
    inner: int


def eye_outline(model: FaceModel, side: Side, points: int = 64) -> tuple[list[Point], EyeGeometry]:
    """Contorno del ojo `side` (`points` puntos) y su geometría básica."""
    eye = model.pose.eye(side)
    inner = side.inner
    happy = clamp(eye.happy)
    blink = model.blink.amount * (1 - happy) * (1 - clamp(eye.crossed))
    openness = max(MIN_OPENNESS, eye.openness * (1 - BLINK_CLOSE * blink))
    pulse = 1 + LEVEL_PULSE * model.level
    rx = EYE_RADIUS * eye.width * pulse
    ry = EYE_RADIUS * eye.height * openness * pulse

    base_x, base_y = side.rest_position
    gaze_x = model.pose.gaze[0] + model.gaze.position[0] + model.noise.jitter[0]
    gaze_y = model.pose.gaze[1] + model.gaze.position[1] + model.noise.jitter[1]
    cx = base_x - inner * eye.spread + gaze_x
    cy = base_y + eye.offset_y + gaze_y - BASS_LIFT * model.bass

    exponent = 2 / max(2.0, eye.squareness)            # 1 = elipse; menor = más cuadrado
    roll = -inner * math.radians(eye.roll)
    cos_r, sin_r = math.cos(roll), math.sin(roll)
    outline: list[Point] = []
    for i in range(points):
        angle = 2 * math.pi * i / points
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        x = rx * math.copysign(abs(cos_a) ** exponent, cos_a)
        y = ry * math.copysign(abs(sin_a) ** exponent, sin_a)
        y = _clip_lids(y, x / rx, ry, inner, eye.lid, eye.tilt, happy)
        outline.append((cx + x * cos_r - y * sin_r, cy + x * sin_r + y * cos_r))
    return outline, EyeGeometry(cx, cy, rx, ry, inner)


def _clip_lids(y: float, u: float, ry: float, inner: int, lid: float, tilt: float, happy: float) -> float:
    """Recorta el punto (u = x/rx, y) con el párpado superior y el recorte curvo «^» inferior."""
    edge = ry * math.sqrt(max(0.0, 1 - u * u))
    top = min(-ry + lid * 2 * ry + tilt * ry * inner * u, edge)
    y = max(y, top)
    if happy > 0.01:
        cut = max(ry * 0.62 * happy - ry * 1.08 * happy * (1 - u * u), -edge)
        y = min(y, cut)
    return y
