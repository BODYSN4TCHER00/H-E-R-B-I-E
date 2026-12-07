import unittest

from cara.core.expressions import EXPRESSION_NAMES, EXPRESSIONS, build
from cara.core.poses import Pose


class ExpressionsTest(unittest.TestCase):
    def test_catalog_is_made_of_poses(self):
        for name, pose in EXPRESSIONS.items():
            self.assertIsInstance(pose, Pose, name)

    def test_names_follow_catalog_order_without_repeats(self):
        self.assertEqual(EXPRESSION_NAMES, tuple(EXPRESSIONS))
        self.assertEqual(len(EXPRESSION_NAMES), len(set(EXPRESSION_NAMES)))

    def test_build_applies_shared_and_per_eye_overrides(self):
        pose = build(eyes=dict(lid=0.2), right=dict(lid=0.5))
        self.assertEqual(pose.left.lid, 0.2)
        self.assertEqual(pose.right.lid, 0.5)

    def test_a_misspelled_parameter_fails_loudly(self):
        with self.assertRaises(TypeError):
            build(eyes=dict(lidd=0.2))
        with self.assertRaises(TypeError):
            build(mouth=dict(lenght=1))


if __name__ == "__main__":
    unittest.main()
