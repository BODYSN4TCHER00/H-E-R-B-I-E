import unittest

from cara.core.expressions import EXPRESSIONS
from cara.core.features import AudioFeatures
from cara.core.model import FaceModel


class FaceModelTest(unittest.TestCase):
    def test_starts_exactly_on_the_chosen_expression(self):
        self.assertEqual(FaceModel("feliz").pose, EXPRESSIONS["feliz"])

    def test_pose_converges_to_the_new_expression(self):
        model = FaceModel("neutral")
        model.set_expression("hablando")
        for _ in range(120):
            model.update(1 / 60)
        self.assertAlmostEqual(model.pose.left.spread, EXPRESSIONS["hablando"].left.spread, places=1)

    def test_pose_moves_gradually(self):
        model = FaceModel("neutral")
        model.set_expression("hablando")
        model.update(1 / 60)
        self.assertTrue(0 < model.pose.left.spread < EXPRESSIONS["hablando"].left.spread)

    def test_unknown_expression_is_rejected(self):
        with self.assertRaises(KeyError):
            FaceModel().set_expression("inexistente")

    def test_audio_is_followed_only_while_active(self):
        model = FaceModel()
        loud = AudioFeatures([1.0] * 24, 0.9, 0.9, True)
        for _ in range(30):
            model.update(1 / 60, loud)
        self.assertTrue(model.listening)
        self.assertGreater(model.level, 0.5)
        self.assertGreater(min(model.spectrum), 0.5)
        for _ in range(60):
            model.update(1 / 60, AudioFeatures())
        self.assertFalse(model.listening)
        self.assertLess(model.level, 0.05)
        self.assertLess(max(model.spectrum), 0.05)


if __name__ == "__main__":
    unittest.main()
