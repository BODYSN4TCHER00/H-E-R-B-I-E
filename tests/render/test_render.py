import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from cara.core.expressions import EXPRESSION_NAMES  # noqa: E402
from cara.core.layout import PANEL_HEIGHT, PANEL_WIDTH  # noqa: E402
from cara.core.model import FaceModel  # noqa: E402
from cara.render import View  # noqa: E402
from cara.render.panel import build_panel  # noqa: E402
from cara.render.snapshots import save_expression_images  # noqa: E402
from cara.render.theme import EYE, mix  # noqa: E402


class RenderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((PANEL_WIDTH, PANEL_HEIGHT))

    def count_eye_pixels(self):
        return sum(
            1 for x in range(0, PANEL_WIDTH, 2) for y in range(0, PANEL_HEIGHT, 2)
            if self.screen.get_at((x, y))[:3] == EYE
        )

    def test_every_expression_draws_something(self):
        view = View(self.screen)
        for name in EXPRESSION_NAMES:
            model = FaceModel(name)
            model.update(0.0)
            view.draw(self.screen, model)
            self.assertGreater(self.count_eye_pixels(), 20, name)

    def test_the_view_adapts_to_a_resized_window(self):
        view = View(self.screen)
        big = pygame.display.set_mode((PANEL_WIDTH * 2, PANEL_HEIGHT * 3))
        view.resize(big)
        view.draw(big, FaceModel())
        self.assertEqual(big.get_size(), (PANEL_WIDTH * 2, PANEL_HEIGHT * 3))
        pygame.display.set_mode((PANEL_WIDTH, PANEL_HEIGHT))

    def test_panel_has_the_requested_size(self):
        self.assertEqual(build_panel((200, 60), 1.0).get_size(), (200, 60))

    def test_mix_endpoints(self):
        self.assertEqual(mix((0, 0, 0), (100, 200, 50), 0.0), (0, 0, 0))
        self.assertEqual(mix((0, 0, 0), (100, 200, 50), 1.0), (100, 200, 50))

    def test_snapshots_write_one_png_per_expression(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = save_expression_images(Path(tmp) / "caras")
            self.assertEqual([p.stem for p in paths], list(EXPRESSION_NAMES))
            self.assertTrue(all(p.stat().st_size > 0 for p in paths))


if __name__ == "__main__":
    unittest.main()
