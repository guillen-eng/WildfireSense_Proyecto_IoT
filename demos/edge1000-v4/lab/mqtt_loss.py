"""Controlled omissions BEFORE MQTT publish, not a radio or TCP loss model."""
import math
import random
from data.scenarios import generador as g
from edge.logic import checked_node


class LossInjector:
    def __init__(self, mode="none", probability=0., outside=.05, seed=1001):
        if mode not in ("none", "iid", "origin", "west", "east"):
            raise ValueError("Invalid loss mode")
        if not all(math.isfinite(x) and 0 <= x <= 1 for x in (probability, outside)):
            raise ValueError("Loss probabilities must be in [0,1]")
        if mode == "none" and probability != 0:
            raise ValueError("Use iid or spatial mode for nonzero loss")
        self.mode, self.probability, self.outside, self.seed = mode, probability, outside, seed
        self.rng = random.Random(seed)
        self.generated = self.omitted = self.zone_generated = self.zone_omitted = 0

    def inside(self, node):
        n = int(checked_node(node)[5:]) - 1
        origin = int(checked_node(g.N3)[5:]) - 1
        dx, dy = n % 32 - origin % 32, n // 32 - origin // 32
        if self.mode == "origin":
            return abs(dx) <= 1 and abs(dy) <= 1
        if self.mode == "west":
            return dx in (-3, -2)
        if self.mode == "east":
            return dx in (2, 3)
        return False

    def omit(self, msg):
        # SOS is a separate reliable application path; no loss injected here.
        if msg["type"] == "sos":
            return False
        self.generated += 1
        spatial = self.mode in ("origin", "west", "east")
        inside = spatial and self.inside(msg["node_id"])
        self.zone_generated += int(inside)
        p = self.probability if not spatial or inside else self.outside
        dropped = self.mode != "none" and self.rng.random() < p
        if dropped:
            self.omitted += 1
            self.zone_omitted += int(inside)
        return dropped

    def report(self, sent, accepted):
        n = self.generated
        spatial = self.mode in ("origin", "west", "east")
        expected = (self.zone_generated * self.probability + (n-self.zone_generated) * self.outside
                    if spatial else n*self.probability)
        return dict(mode=self.mode, probability=self.probability, outside_probability=self.outside,
                    loss_seed=self.seed, generated=n, omitted=self.omitted,
                    zone_generated=self.zone_generated, zone_omitted=self.zone_omitted,
                    outside_generated=n-self.zone_generated, outside_omitted=self.omitted-self.zone_omitted,
                    expected_omission_fraction=expected/n if n else None,
                    observed_omission_fraction=self.omitted/n if n else None,
                    published=sent, accepted_snapshot=accepted,
                    conditional_pdr=accepted/sent if sent else None,
                    total_delivery_fraction=accepted/n if n else None,
                    accounting_ok=(n == sent+self.omitted))
