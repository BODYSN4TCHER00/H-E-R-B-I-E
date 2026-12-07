"""Genera una imagen por expresión, sin abrir ventana (útil para revisar el diseño y en pruebas)."""
import os
from pathlib import Path

import pygame

from cara.core.expressions import EXPRESSION_NAMES
from cara.core.layout import PANEL_HEIGHT, PANEL_WIDTH
from cara.core.model import FaceModel
from cara.render.view import View


def save_expression_images(directory: str | Path, scale: float = 1.0) -> list[Path]:
    """Guarda ``<expresión>.png`` en `directory` (se crea si no existe) y devuelve las rutas."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    pygame.init()
    screen = pygame.display.set_mode((int(PANEL_WIDTH * scale), int(PANEL_HEIGHT * scale)))
    view = View(screen)
    paths = []
    for name in EXPRESSION_NAMES:
        model = FaceModel(name)
        model.gaze.enabled = False
        model.blink.enabled = False
        model.update(0.0)
        view.draw(screen, model)
        path = out / f"{name}.png"
        pygame.image.save(screen, str(path))
        paths.append(path)
    return paths
