"""Primitivas de dibujo sobre una superficie de pygame.

Todas reciben `scale`, los píxeles que mide una unidad lógica del panel.
"""
import math
import random

import pygame

from cara.core.mathutil import Point
from cara.render.theme import Color


def stroke(
    surface: pygame.Surface, points: list[Point], scale: float, color: Color, width: float,
    closed: bool = False,
) -> None:
    """Polilínea gruesa con uniones y puntas redondeadas."""
    pixels = [(x * scale, y * scale) for x, y in points]
    thickness = max(1, int(width * scale))
    if len(pixels) > 1:
        pygame.draw.lines(surface, color, closed, pixels, thickness)
    if thickness > 2:
        for p in pixels:
            pygame.draw.circle(surface, color, p, thickness // 2)


def sketch(
    surface: pygame.Surface, points: list[Point], scale: float, seed: int, color: Color,
    width: float, closed: bool = False,
) -> None:
    """Contorno a mano alzada: un bucle con ruido ligero que no cierra exacto.

    La misma `seed` da el mismo trazo; cambiarla hace "temblar" el dibujo.
    `closed` fuerza a que el trazo complete la vuelta.
    """
    rng = random.Random(seed)
    n = len(points)
    start = rng.randrange(n)
    count = int(n * (1.04 if closed else rng.uniform(0.93, 1.04)))
    cx = sum(p[0] for p in points) / n
    cy = sum(p[1] for p in points) / n
    spread = rng.uniform(0.6, 1.4)
    pixels = []
    for k in range(count):
        x, y = points[(start + k) % n]
        noise = rng.uniform(-0.55, 0.55)
        grow = 1 + 0.045 * (k / count) * spread           # el trazo se abre un poco al final
        pixels.append(((cx + (x - cx) * grow + noise) * scale, (cy + (y - cy) * grow + noise) * scale))
    if len(pixels) > 1:
        pygame.draw.lines(surface, color, False, pixels, max(1, int(width * scale)))


def circle_points(cx: float, cy: float, radius: float, count: int = 40) -> list[Point]:
    """`count` puntos equiespaciados sobre un círculo."""
    return [
        (cx + radius * math.cos(2 * math.pi * i / count), cy + radius * math.sin(2 * math.pi * i / count))
        for i in range(count)
    ]
