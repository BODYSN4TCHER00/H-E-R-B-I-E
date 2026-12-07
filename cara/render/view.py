"""Vista: escala el panel a la ventana conservando la proporción y suaviza los bordes."""
import pygame

from cara.core.layout import PANEL_HEIGHT, PANEL_WIDTH
from cara.core.model import FaceModel
from cara.render.face_renderer import FaceRenderer
from cara.render.panel import build_panel


class View:
    """Dibuja el panel con la cara dentro de una ventana de cualquier tamaño.

    Renderiza al doble de resolución y reduce (supermuestreo) para que los trazos salgan suaves.
    Llama a :meth:`resize` cada vez que cambie el tamaño de la ventana.
    """

    SUPERSAMPLE = 2

    def __init__(self, screen: pygame.Surface) -> None:
        self.resize(screen)

    def resize(self, screen: pygame.Surface) -> None:
        """Recalcula tamaños y recrea el fondo para el tamaño actual de `screen`."""
        width, height = screen.get_size()
        scale = min(width / PANEL_WIDTH, height / PANEL_HEIGHT)
        self._fit = (max(1, int(PANEL_WIDTH * scale)), max(1, int(PANEL_HEIGHT * scale)))
        self._offset = ((width - self._fit[0]) // 2, (height - self._fit[1]) // 2)
        pixels_per_unit = self.SUPERSAMPLE * scale
        big = (int(PANEL_WIDTH * pixels_per_unit), int(PANEL_HEIGHT * pixels_per_unit))
        self._panel = build_panel(big, pixels_per_unit)
        self._layer = pygame.Surface(big, pygame.SRCALPHA)
        self._renderer = FaceRenderer(pixels_per_unit)

    def draw(self, screen: pygame.Surface, model: FaceModel) -> None:
        """Pinta un fotograma completo sobre `screen`."""
        screen.fill((0, 0, 0))
        self._renderer.draw(self._layer, model)
        frame = self._panel.copy()
        frame.blit(self._layer, (0, 0))
        screen.blit(pygame.transform.smoothscale(frame, self._fit), self._offset)
