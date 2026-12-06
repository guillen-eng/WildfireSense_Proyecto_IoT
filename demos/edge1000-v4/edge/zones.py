"""Bounded per-run spatial aggregates; 4x4 blocks match cloud.readings.

All accepted readings contribute (including suspect sensors, counted separately).
Windows use wall-clock flush cadence, while from_ts/to_ts are reading-time seconds.
No labels, predictions, or model weights are modified.
"""
from collections import OrderedDict, Counter
import math

GRID = 32
SIDE = 4
FIELDS = ("pm25", "pm10", "temperature", "humidity")
SCHEMA = "zones-v1"


def zone_for(node):
    idx = int(node[5:]) - 1
    if not 0 <= idx < GRID * GRID:
        raise ValueError("outside grid")
    return f"z_{idx // GRID // SIDE}_{idx % GRID // SIDE}"


def expected_counts(nodes):
    if type(nodes) is not int or not 1 <= nodes <= 1024:
        raise ValueError("expected nodes must be 1..1024")
    return Counter(zone_for(f"node_{i:04d}") for i in range(1, nodes + 1))


class Bucket:
    def __init__(self):
        self.n = 0
        self.sums = [0.0] * 4
        self.lo = [math.inf] * 4
        self.hi = [-math.inf] * 4
        self.nodes = set()
        self.suspect = set()
        self.alarm = set()

    def observe(self, node, values, health, alarm):
        self.n += 1
        self.nodes.add(node)
        if health != "OK":
            self.suspect.add(node)
        if alarm:
            self.alarm.add(node)
        for i, v in enumerate(values):
            self.sums[i] += v
            self.lo[i] = min(self.lo[i], v)
            self.hi[i] = max(self.hi[i], v)

    def report(self, zone, expected):
        out = dict(zone=zone, n=self.n, reporting_nodes=len(self.nodes),
                   expected_nodes=expected, suspect_nodes=len(self.suspect),
                   alarm_nodes=len(self.alarm))
        for i, name in enumerate(FIELDS):
            out["mean_" + name] = round(self.sums[i] / self.n, 3) if self.n else None
            out["min_" + name] = self.lo[i] if self.n else None
            out["max_" + name] = self.hi[i] if self.n else None
        return out


class ZoneWindows:
    def __init__(self, expected_nodes=1000, max_runs=4):
        self.expected_nodes = expected_nodes
        self.expected = expected_counts(expected_nodes)
        self.max_runs = max_runs
        self.runs = OrderedDict()
        self.evicted_readings = 0

    def observe(self, run, node, stamp, values, health, alarm):
        if run not in self.runs:
            if len(self.runs) >= self.max_runs:
                _, old = self.runs.popitem(last=False)
                self.evicted_readings += sum(b.n for b in old["buckets"].values())
            self.runs[run] = dict(from_ts=stamp, to_ts=stamp, buckets={})
        self.runs.move_to_end(run)
        current = self.runs[run]
        current["from_ts"] = min(current["from_ts"], stamp)
        current["to_ts"] = max(current["to_ts"], stamp)
        key = zone_for(node)
        bucket = current["buckets"].get(key)
        if bucket is None:
            bucket = current["buckets"][key] = Bucket()
        bucket.observe(node, values, health, alarm)

    def drain(self):
        for run, window in self.runs.items():
            zones = []
            for y in range(8):
                for x in range(8):
                    key = f"z_{y}_{x}"
                    bucket = window["buckets"].get(key) or Bucket()
                    zones.append(bucket.report(key, self.expected[key]))
            yield dict(schema=SCHEMA, run_id=run, computed_by="edge",
                       from_ts=window["from_ts"], to_ts=window["to_ts"],
                       expected_nodes=self.expected_nodes, zones=zones)
        self.runs.clear()
