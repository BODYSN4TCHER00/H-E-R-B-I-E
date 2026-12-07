import unittest

from cara.core.expressions import EXPRESSION_NAMES
from cara.core.features import SILENCE, AudioFeatures
from cara.core.geometry import eye_outline, mouth_line
from cara.core.layout import CENTER_X, Side
from cara.core.model import FaceModel


def settled(name, audio=SILENCE):
    model = FaceModel(name)
    model.gaze.enabled = False
    model.blink.enabled = False
    model.update(1 / 60, audio)
    return model


def mouth_of(model):
    (_, left), (_, right) = eye_outline(model, Side.LEFT), eye_outline(model, Side.RIGHT)
    return mouth_line(model, left, right)


class EyeGeometryTest(unittest.TestCase):
    def test_every_expression_gives_a_complete_outline(self):
        for name in EXPRESSION_NAMES:
            for side in Side:
                outline, geo = eye_outline(settled(name), side)
                self.assertEqual(len(outline), 64, name)
                self.assertGreater(geo.rx, 0, name)

    def test_sleepy_eyes_are_flatter_than_neutral(self):
        _, calm = eye_outline(settled("calma"), Side.LEFT)
        _, neutral = eye_outline(settled("neutral"), Side.LEFT)
        self.assertLess(calm.ry, neutral.ry / 3)

    def test_eyes_spread_apart_when_talking(self):
        _, talking = eye_outline(settled("hablando"), Side.LEFT)
        _, neutral = eye_outline(settled("neutral"), Side.LEFT)
        self.assertLess(talking.cx, neutral.cx)

    def test_eyes_mirror_each_other(self):
        _, left = eye_outline(settled("plano"), Side.LEFT)
        _, right = eye_outline(settled("plano"), Side.RIGHT)
        self.assertAlmostEqual(CENTER_X - left.cx, right.cx - CENTER_X)


class MouthGeometryTest(unittest.TestCase):
    def test_hidden_when_the_expression_has_no_mouth(self):
        for name in ("calma", "esceptico", "muerto", "sorprendido"):
            self.assertIsNone(mouth_of(settled(name)), name)

    def test_runs_left_to_right_across_the_center(self):
        xs = [x for x, _ in mouth_of(settled("neutral"))]
        self.assertEqual(xs, sorted(xs))
        self.assertLess(xs[0], CENTER_X)
        self.assertGreater(xs[-1], CENTER_X)

    def test_audio_changes_the_shape(self):
        quiet = mouth_of(settled("hablando"))
        loud = mouth_of(settled("hablando", AudioFeatures([1.0] * 24, 0.8, 0.8, True)))
        self.assertEqual(len(quiet), len(loud))
        self.assertNotEqual([round(y, 3) for _, y in quiet], [round(y, 3) for _, y in loud])


if __name__ == "__main__":
    unittest.main()
