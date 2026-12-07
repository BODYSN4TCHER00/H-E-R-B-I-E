"""Fondo del panel: rectángulo redondeado con una textura vertical muy tenue."""
import random

import pygame

from cara.render.theme import CORNER_RADIUS, PANEL

TEXTURE_SEED = 7


def build_panel(size: tuple[int, int], scale: float) -> pygame.Surface:
    """Superficie del panel de `size` píxeles; `scale` son los píxeles por unidad lógica."""
    width, height = size
    radius = int(CORNER_RADIUS * scale)
    panel = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(panel, PANEL, (0, 0, width, height), border_radius=radius)

    rng = random.Random(TEXTURE_SEED)
    texture = pygame.Surface(size, pygame.SRCALPHA)
    step = max(2, int(2.2 * scale))
    for x in range(0, width, step):
        v = rng.choice((-1, 1)) * rng.randint(2, 5)
        color = (255, 255, 255, v) if v > 0 else (0, 0, 0, -v * 3)
        pygame.draw.line(texture, color, (x, 0), (x, height), max(1, step // 2))

    mask = pygame.Surface(size, pygame.SRCALPHA)            # la textura no sale del panel
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, width, height), border_radius=radius)
    texture.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    panel.blit(texture, (0, 0))
    return panel
