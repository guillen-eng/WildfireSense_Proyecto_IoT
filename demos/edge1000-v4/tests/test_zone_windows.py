import copy
import tempfile
import unittest
from pathlib import Path
from edge.zones import ZoneWindows, zone_for, expected_counts
from edge.transport import wire
from cloud.analysis import summarize
from cloud.app import AlertStore
from cloud.readings import grid_position


def window(ident="z1", generated="2026-12-06T16:00:00+00:00"):
    agg = ZoneWindows()
    agg.observe("r1", "node_0001", 10, (5, 10, 20, 60), "OK", False)
    agg.observe("r1", "node_0001", 20, (9, 14, 24, 50), "SOSPECHOSO", True)
    agg.observe("r1", "node_0002", 15, (7, 12, 22, 55), "OK", False)
    agg.observe("r1", "node_1000", 11, (8, 16, 18, 70), "OK", False)
    obj, = agg.drain()
    obj.update(event_id=ident, generated_at=generated)
    return obj


class ZoneTests(unittest.TestCase):
    def test_grid_matches_cloud_for_every_node(self):
        for i in range(1, 1025):
            n = f"node_{i:04d}"
            self.assertEqual(zone_for(n), grid_position(n)[0])
        self.assertEqual(sum(expected_counts(1000).values()), 1000)

    def test_counts_means_and_empty(self):
        s = summarize(window())
        self.assertEqual(len(s["zones"]), 64)
        self.assertEqual(sum(z["n"] for z in s["zones"]), 4)
        z = s["zones"][0]
        self.assertEqual((z["n"], z["reporting_nodes"], z["mean_pm25"]), (3, 2, 7))
        self.assertEqual((z["suspect_nodes"], z["alarm_nodes"], z["min_humidity"]), (1, 1, 50))
        self.assertIsNone(s["zones"][1]["mean_pm25"])

    def test_separate_runs_and_bounded_state(self):
        agg = ZoneWindows(max_runs=1)
        for run in ("r1", "r2"):
            agg.observe(run, "node_0001", 10, (5, 10, 20, 60), "OK", False)
        self.assertEqual(agg.evicted_readings, 1)
        self.assertEqual([x["run_id"] for x in agg.drain()], ["r2"])
        self.assertEqual(list(agg.drain()), [])

    def test_reject_invalid(self):
        for mutate in (lambda d: d["zones"].pop(),
                       lambda d: d["zones"][0].update(reporting_nodes=99),
                       lambda d: d["zones"][0].update(mean_pm25=float("nan")),
                       lambda d: d["zones"][1].update(mean_pm25=0)):
            d = window()
            mutate(d)
            with self.assertRaises(ValueError):
                summarize(d)

    def test_store_recovery_and_out_of_order(self):
        with tempfile.TemporaryDirectory() as d:
            store = AlertStore(Path(d) / "cloud.sqlite")
            new = window("new")
            old = window("old", "2026-12-06T15:00:00+00:00")
            old["run_id"] = "old-run"
            self.assertEqual(store.ingest_summary(wire(new).encode()), ("inserted", "new"))
            self.assertEqual(store.ingest_summary(wire(new).encode()), ("duplicate", "new"))
            conflict = copy.deepcopy(new)
            conflict["run_id"] = "conflict"
            self.assertEqual(store.ingest_summary(wire(conflict).encode()), ("conflict", "new"))
            self.assertEqual(store.ingest_summary(wire(old).encode()), ("inserted", "old"))
            reopened = AlertStore(Path(d) / "cloud.sqlite")
            self.assertEqual(reopened.stats()["total_zone_windows"], 2)
            self.assertEqual(reopened.stats()["total_summaries"], 0)
            self.assertEqual(reopened.zones()[0]["run_id"], "r1")


if __name__ == "__main__":
    unittest.main()
