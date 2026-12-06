import unittest
from lab.mqtt_loss import LossInjector
from lab.fleet import fleet
from data.scenarios import generador as g
from edge.logic import checked_node


class MqttLossTests(unittest.TestCase):
    def test_none_and_sos(self):
        p = LossInjector()
        for _, msg in fleet(nodes=9, cycles=3):
            self.assertFalse(p.omit(msg))
        self.assertEqual(p.generated, 27)
        self.assertEqual(p.omitted, 0)
        self.assertTrue(p.report(27,27)["accounting_ok"])

    def test_reproducibility_and_accounting(self):
        a,b = LossInjector("iid", .3, seed=123),LossInjector("iid", .3, seed=123)
        for _, msg in fleet(nodes=25,cycles=10,scene="normal"):
            self.assertEqual(a.omit(msg), b.omit(msg))
        self.assertGreater(a.omitted,0)
        self.assertLess(a.omitted,250)
        r=a.report(250-a.omitted,250-a.omitted)
        self.assertTrue(r["accounting_ok"])
        self.assertEqual(r["conditional_pdr"],1)
        self.assertAlmostEqual(r["total_delivery_fraction"],1-r["observed_omission_fraction"])

    def test_spatial_blackout_and_sos_bypass(self):
        p=LossInjector("origin",1.,outside=0.)
        node=checked_node(g.N3)
        self.assertTrue(p.omit(dict(type="reading",node_id=node)))
        self.assertFalse(p.omit(dict(type="sos",node_id=node)))
        outside=next(checked_node(n) for n in range(1,1025) if not p.inside(n))
        self.assertFalse(p.omit(dict(type="reading",node_id=outside)))
        r=p.report(1,1)
        self.assertEqual((r["generated"],r["zone_generated"],r["zone_omitted"]),(2,1,1))
        self.assertEqual(r["expected_omission_fraction"],.5)
