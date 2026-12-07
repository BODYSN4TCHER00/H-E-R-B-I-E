"""Dibuja un :class:`~cara.core.model.FaceModel` (ojos, boca y extras) en una superficie."""
import random

import pygame

from cara.core.geometry import EyeGeometry, eye_outline, mouth_line
from cara.core.layout import Side
from cara.core.mathutil import clamp
from cara.core.model import FaceModel
from cara.render.primitives import circle_points, sketch, stroke
from cara.render.theme import EYE, EYE_DARK, MOUTH, MOUTH_DARK, MOUTH_WIDTH, PANEL, mix

TONGUE_SHAPE = [(-10, -4), (9, -5), (6, 3), (1, 10), (-3, 3)]
RING_RADIUS = 14                # radio de la boca redonda
TONGUE_SCALE = 1.5


class FaceRenderer:
    """Pinta la cara con un estilo a mano alzada.

    Args:
        scale: píxeles por unidad lógica de la superficie donde se dibuja.
    """

    def __init__(self, scale: float) -> None:
        self.scale = scale

    def draw(self, surface: pygame.Surface, model: FaceModel) -> None:
        """Borra `surface` (queda transparente) y dibuja la cara encima."""
        surface.fill((0, 0, 0, 0))
        eyes = self._draw_eyes(surface, model)
        self._draw_mouth(surface, model, eyes)
        self._draw_extras(surface, model, eyes)

    def _draw_eyes(self, surface: pygame.Surface, model: FaceModel) -> dict[Side, EyeGeometry]:
        """Dibuja ambos ojos y devuelve su geometría."""
        seed = model.noise.seed
        geometry = {}
        for side in Side:
            outline, geo = eye_outline(model, side)
            geometry[side] = geo
            crossed = clamp(model.pose.eye(side).crossed)       # 1 = ojo tachado
            index = 1 if side is Side.LEFT else 2
            fill = mix(EYE, PANEL, crossed)
            pygame.draw.polygon(surface, fill, [(x * self.scale, y * self.scale) for x, y in outline])
            if crossed < 0.95:
                sketch(surface, outline, self.scale, seed + index, mix(EYE_DARK, PANEL, crossed), 1.3)
                sketch(surface, outline, self.scale, seed + 10 + index, mix(EYE, PANEL, crossed), 1.1)
            if crossed > 0.03:
                self._draw_cross(surface, geo, mix(PANEL, EYE, crossed), seed + 20 + index)
        return geometry

    def _draw_cross(self, surface: pygame.Surface, eye: EyeGeometry, color: tuple[int, int, int], seed: int) -> None:
        """Aro con una X dentro, para el ojo tachado."""
        radius = eye.rx * 1.05
        sketch(surface, circle_points(eye.cx, eye.cy, radius), self.scale, seed, color, 3.0, closed=True)
        reach = radius * 0.42
        rng = random.Random(seed + 10)
        for sign in (1, -1):
            wobble = [rng.uniform(-0.8, 0.8) for _ in range(4)]       # la mano nunca es exacta
            start = (eye.cx - reach * sign + wobble[0], eye.cy - reach + wobble[1])
            end = (eye.cx + reach * sign + wobble[2], eye.cy + reach + wobble[3])
            stroke(surface, [start, end], self.scale, color, 4.6)

    def _draw_mouth(self, surface: pygame.Surface, model: FaceModel, eyes: dict[Side, EyeGeometry]) -> None:
        """La boca usa siempre el mismo trazo (doble línea amarilla); solo cambia su forma."""
        line = mouth_line(model, eyes[Side.LEFT], eyes[Side.RIGHT])
        if line:
            stroke(surface, [(x, y + 1.4) for x, y in line], self.scale, MOUTH_DARK, 1.2)
            stroke(surface, line, self.scale, MOUTH, MOUTH_WIDTH)

    def _draw_extras(self, surface: pygame.Surface, model: FaceModel, eyes: dict[Side, EyeGeometry]) -> None:
        """Boca redonda y lengüita; se funden con el panel al aparecer o desaparecer."""
        left, right = eyes[Side.LEFT], eyes[Side.RIGHT]
        mid_x, mid_y = (left.cx + right.cx) / 2, (left.cy + right.cy) / 2
        mouth = model.pose.mouth
        if mouth.ring > 0.03:
            radius = RING_RADIUS * (0.4 + 0.6 * mouth.ring) + 7 * model.level
            sketch(surface, circle_points(mid_x, mid_y + 17, radius, 28), self.scale,
                   model.noise.seed + 41, mix(PANEL, MOUTH, mouth.ring), 3.6, closed=True)
        if mouth.tongue > 0.03:
            k = TONGUE_SCALE * mouth.tongue
            points = [(mid_x + k * x, mid_y + 22 + k * y) for x, y in TONGUE_SHAPE]
            stroke(surface, points, self.scale, mix(PANEL, MOUTH, mouth.tongue), 3.8)
