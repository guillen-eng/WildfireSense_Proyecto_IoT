import math
import unittest
from lab.episodes import make_scene, SCENES
from lab.joint_background_study import climate_function


class JointBackgroundTests(unittest.TestCase):
    def test_harmonic_and_clipping(self):
        c = climate_function([[20, 50], [4, 10], [2, -3]], [1, 5])
        for h, want in [(0, (23, 52)), (6, (25, 65)), (12, (19, 58))]:
            for actual, expected in zip(c(h*3600), want):
                self.assertAlmostEqual(actual, expected)
        self.assertEqual(climate_function([[20, 95], [0, 0], [0, 0]], [0, 15])(0)[1], 100)

    def test_climate_does_not_change_pm_truth_or_timestamps(self):
        c = climate_function([[23, 57], [-7, 20], [-5, 13]], [1, -3])
        for scene in SCENES:
            a, n, t = make_scene(1501, scene, pm_background=(13, 38))
            b, n2, t2 = make_scene(1501, scene, pm_background=(13, 38), climate=c)
            self.assertEqual((n,t), (n2,t2))
            def pm_and_truth(rows):
                return [(node, stamp, v[:2], label) for node, stamp, v, label in rows]
            self.assertEqual(pm_and_truth(a), pm_and_truth(b))


if __name__ == '__main__':
    unittest.main()
