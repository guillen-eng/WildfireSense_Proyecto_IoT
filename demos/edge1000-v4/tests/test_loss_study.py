import unittest

from lab import loss_study as ls
from lab.robustness import evaluate


class LossStudyTest(unittest.TestCase):
    def test_grid_origin(self):
        self.assertEqual(ls.grid_xy(496), (15, 15))

    def test_zone_sizes(self):
        nodes = range(1, 1025)
        self.assertEqual(sum(ls.zone_nodes("origen")(n) for n in nodes), 9)
        self.assertEqual(sum(ls.zone_nodes("oeste")(n) for n in nodes), 64)
        self.assertEqual(sum(ls.zone_nodes("este")(n) for n in nodes), 64)

    def test_drop_extremes(self):
        msgs = [{"id": i % 3 + 1} for i in range(300)]
        self.assertEqual(len(ls.drop(msgs, lambda n: 0.0, 1)), 300)
        self.assertEqual(len(ls.drop(msgs, lambda n: 1.0, 1)), 0)
        kept = ls.drop(msgs, lambda n: 1.0 if n == 2 else 0.0, 1)
        self.assertEqual({m["id"] for m in kept}, {1, 3})

    def test_drop_is_reproducible(self):
        msgs = [{"id": 5}] * 200
        self.assertEqual(len(ls.drop(msgs, lambda n: 0.3, 7)), len(ls.drop(msgs, lambda n: 0.3, 7)))

    def test_no_loss_matches_existing_replay(self):
        msgs, onset = ls.load("fuego_rapido")
        first, _ = ls.replay(msgs, "ml")
        ref = evaluate(msgs, loss=0, duplicates=0, jitter_s=0, truth_onset=onset)
        self.assertAlmostEqual(first - onset, ref["suspected_fire_delay_s"], places=1)

    def test_blackout_everywhere_detects_nothing(self):
        row = ls.one(("fuego_rapido", "ml", "iid", 1.0, 0))
        self.assertEqual(row["detected"], 0)
        self.assertEqual(row["kept"], 0)


if __name__ == "__main__":
    unittest.main()
