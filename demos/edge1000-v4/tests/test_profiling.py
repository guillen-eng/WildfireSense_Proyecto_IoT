import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from edge.logic import Engine, READINGS, SOS
from edge.main import Gateway
from edge.profiling import Profiler
from edge.transport import wire
from lab.fleet import fleet


class ProfileTests(unittest.TestCase):
    def test_bounds_and_quantile_scope(self):
        p = Profiler(max_runs=1, sample_limit=3)
        for ns in (1, 2, 3, 4):
            p.add("a", "filters", ns * 1000000)
        p.add("b", "filters", 100)
        p.add(None, "status", 100)
        s = p.snapshot()
        self.assertEqual(list(s["runs"]), ["a"])
        self.assertEqual(s["overflow_calls"], 1)
        row = s["runs"]["a"]["filters"]
        self.assertEqual((row["count"], row["sample_count"], row["total_ms"], row["mean_ms"]), (4,3,10,2.5))
        self.assertEqual((row["p50_ms"],row["p95_ms"],row["p99_ms"]), (3,4,4))
        self.assertIn("status", s["service"])

    def test_engine_parity(self):
        p = Profiler()
        plain, measured = Engine(), Engine(profiler=p)
        for _, msg in fleet(nodes=9, cycles=48, scene="fast_fire", run="same"):
            topic = SOS if msg["type"] == "sos" else READINGS + msg["node_id"]
            self.assertEqual(plain.handle(topic,msg), measured.handle(topic,msg))
        self.assertEqual(plain.accepted, measured.accepted)
        for stage in ("validation","state_health","filters","rf_predict","decision"):
            self.assertEqual(p.snapshot()["runs"]["same"][stage]["count"], measured.accepted)

    def test_gateway_report_and_disabled(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for flag in ("0","1"):
                with patch.dict(os.environ, {"EDGE_PROFILE":flag, "EDGE_DB":str(root/(flag+".db")),
                                             "EDGE_PROFILE_PATH":str(root/"profile.json")}):
                    gw = Gateway()
                    gw.client.publish = lambda *a, **k: SimpleNamespace(rc=0)
                    for _,msg in fleet(nodes=5, cycles=4, scene="normal",run="normal"):
                        gw.on_message(None,None,SimpleNamespace(topic=READINGS+msg["node_id"],payload=wire(msg).encode(),qos=0))
                    gw.tick()
                    self.assertEqual(gw.engine.accepted,20)
                    if flag == "0":
                        self.assertIsNone(gw.profile)
                        self.assertFalse((root/"profile.json").exists())
                    else:
                        report = json.loads((root/"profile.json").read_text())
                        self.assertEqual(report["runs"]["normal"]["callback"]["count"],20)
                        self.assertEqual(report["runs"]["normal"]["zone_observe"]["count"],20)
                        self.assertIn("zone_flush",report["service"])
                    gw.store.db.close()


if __name__ == "__main__":
    unittest.main()
