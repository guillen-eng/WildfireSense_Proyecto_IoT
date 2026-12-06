import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import json
from edge.profiling import Profiler, AckTracker
from lab import mqtt_run


class ExtendedProfileTests(unittest.TestCase):
    def test_ack_first_send_retry_and_bound(self):
        p = Profiler()
        a = AckTracker(p, limit=2)
        a.sent("a","ack_alert","r",100)
        a.sent("a","ack_alert","r",300)
        a.confirmed("a",1100)
        a.confirmed("a",1200)
        self.assertEqual(p.snapshot()["runs"]["r"]["ack_alert"]["total_ms"], .001)
        self.assertEqual(p.counters["ack_republish"],1)
        self.assertEqual(p.counters["ack_unmatched"],1)
        for key in ("b","c","d"):
            a.sent(key,"ack_summary",None,100)
        self.assertEqual(p.counters["ack_tracking_evictions"],1)
        self.assertEqual(p.counters["ack_pending"],2)

    def test_cloud_role_report(self):
        p = Profiler(role="cloud")
        self.assertEqual(p.call(None,"cloud_summary",lambda: "stored"),"stored")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"profile.json"
            p.write(path)
            s = json.loads(path.read_text())
            self.assertEqual(s["schema"],"cloud-profile-v1")
            self.assertEqual(s["service"]["cloud_summary"]["count"],1)

    def test_simulator_profile(self):
        class FakePool:
            def __init__(self,*args):
                self.status = {"readings":0}
                self.clients = [SimpleNamespace(publish=self.publish)]
            def publish(self,*args,**kwargs):
                self.status["readings"] += 1
                return SimpleNamespace(rc=0)
            def pump(self,*args): pass
            def wait(self,test,*args):
                assert test()
            def close(self): pass
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"result.json"
            args = SimpleNamespace(host="x",port=1883,clients=1,nodes=1,cycles=2,
                                   period=1,seed=42,speed=1000000,scene="normal",
                                   file=None,out=path,profile=True)
            with patch.object(mqtt_run,"Pool",FakePool):
                mqtt_run.run(args)
            s = json.loads(path.read_text())
            stages = s["simulator_profile"]["runs"][s["run_id"]]
            self.assertEqual(s["sent"],2)
            self.assertEqual(stages["generate"]["count"],3)
            self.assertEqual(stages["serialize"]["count"],2)
            self.assertEqual(stages["publish_call"]["count"],2)
            self.assertEqual(stages["schedule_lateness"]["count"],2)


if __name__ == "__main__":
    unittest.main()
