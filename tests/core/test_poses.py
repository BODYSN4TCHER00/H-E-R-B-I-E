import dataclasses
import unittest

from cara.core.expressions import EXPRESSIONS
from cara.core.layout import Side
from cara.core.poses import EyePose, MouthPose, Pose, blend


class BlendTest(unittest.TestCase):
    def setUp(self):
        self.a = EXPRESSIONS["neutral"]
        self.b = EXPRESSIONS["hablando"]

    def test_endpoints(self):
        self.assertEqual(blend(self.a, self.b, 0.0), self.a)
        self.assertEqual(blend(self.a, self.b, 1.0), self.b)

    def test_midpoint_is_halfway_for_every_field(self):
        mid = blend(self.a, self.b, 0.5)
        self.assertAlmostEqual(mid.left.spread, (self.a.left.spread + self.b.left.spread) / 2)
        self.assertAlmostEqual(mid.mouth.dip, (self.a.mouth.dip + self.b.mouth.dip) / 2)

    def test_result_has_the_same_types(self):
        mid = blend(self.a, self.b, 0.3)
        self.assertIsInstance(mid, Pose)
        self.assertIsInstance(mid.left, EyePose)
        self.assertIsInstance(mid.mouth, MouthPose)
        self.assertIsInstance(mid.gaze, tuple)

    def test_gaze_tuple_is_blended(self):
        a = dataclasses.replace(self.a, gaze=(0.0, 0.0))
        b = dataclasses.replace(self.a, gaze=(10.0, -4.0))
        self.assertEqual(blend(a, b, 0.5).gaze, (5.0, -2.0))

    def test_poses_are_immutable(self):
        with self.assertRaises(dataclasses.FrozenInstanceError):
            self.a.shake = 1.0

    def test_eye_by_side(self):
        pose = EXPRESSIONS["esceptico"]
        self.assertIs(pose.eye(Side.LEFT), pose.left)
        self.assertIs(pose.eye(Side.RIGHT), pose.right)
        self.assertNotEqual(pose.left, pose.right)


if __name__ == "__main__":
    unittest.main()
