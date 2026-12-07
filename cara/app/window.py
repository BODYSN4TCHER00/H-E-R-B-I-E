"""Ventana de pygame: traduce teclado y eventos a acciones del controlador y dibuja la cara."""
from collections.abc import Callable
from functools import partial

import pygame

from cara.app.controller import FaceController
from cara.core.expressions import EXPRESSION_NAMES
from cara.core.layout import PANEL_HEIGHT, PANEL_WIDTH
from cara.render import View

FPS = 60


class FaceWindow:
    """Abre la ventana y mantiene el bucle principal hasta que se cierra.

    Teclas: 1-9 y 0 eligen expresión; Espacio/→/← cambian; S escucha sí/no; M cambia la fuente de
    audio; R recalibra; A ciclo automático; G mirada aleatoria; F/F11 pantalla completa; Esc/Q salen.
    """

    def __init__(self, controller: FaceController) -> None:
        pygame.init()
        self._controller = controller
        scale = controller.settings.scale
        self._size = (int(PANEL_WIDTH * scale), int(PANEL_HEIGHT * scale))
        self._screen = pygame.display.set_mode(self._size, pygame.RESIZABLE)
        self._view = View(self._screen)
        self._fullscreen = False
        self._running = True
        self._keymap = self._build_keymap()

    def run(self) -> None:
        """Bucle principal; vuelve cuando el usuario cierra la ventana."""
        self._controller.start()
        clock = pygame.time.Clock()
        while self._running:
            self._handle_events()
            self._controller.tick(clock.tick(FPS) / 1000)
            pygame.display.set_caption(self._controller.title)
            self._view.draw(self._screen, self._controller.model)
            pygame.display.flip()
        pygame.quit()

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
            elif event.type == pygame.VIDEORESIZE:
                self._view.resize(self._screen)
            elif event.type == pygame.KEYDOWN and event.key in self._keymap:
                self._keymap[event.key]()

    def _build_keymap(self) -> dict[int, Callable[[], None]]:
        c = self._controller
        keymap: dict[int, Callable[[], None]] = {
            pygame.K_ESCAPE: self._quit, pygame.K_q: self._quit,
            pygame.K_SPACE: partial(c.step, 1), pygame.K_RIGHT: partial(c.step, 1),
            pygame.K_LEFT: partial(c.step, -1),
            pygame.K_s: c.toggle_listening, pygame.K_m: c.toggle_source,
            pygame.K_r: c.recalibrate_audio, pygame.K_a: c.toggle_auto_cycle,
            pygame.K_g: c.toggle_random_gaze,
            pygame.K_f: self._toggle_fullscreen, pygame.K_F11: self._toggle_fullscreen,
        }
        digits = [pygame.K_1 + i for i in range(9)] + [pygame.K_0]       # 1..9 y luego 0
        for index, key in enumerate(digits[: len(EXPRESSION_NAMES)]):
            keymap[key] = partial(c.select, index)
        return keymap

    def _quit(self) -> None:
        self._running = False

    def _toggle_fullscreen(self) -> None:
        self._fullscreen = not self._fullscreen
        self._screen = (
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if self._fullscreen
            else pygame.display.set_mode(self._size, pygame.RESIZABLE)
        )
        self._view.resize(self._screen)
