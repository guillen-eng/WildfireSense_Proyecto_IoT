"""Sensor -> edge loss study on the team scenarios (offline, application level).

A1: every message is lost independently with probability eps.
A2: loss depends on the node position (a "hill" zone with a high eps).
It does NOT emulate Wi-Fi/LoRa propagation or MQTT QoS: it drops readings
before they reach the decision engine and measures what the engine still does.
"""

import argparse
import csv
import json
import random
import statistics
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

from edge.logic import Engine, READINGS, SOS, adapt

ROOT = Path(__file__).resolve().parents[1]
SCEN = ROOT / "data" / "scenarios"
EPOCH = 1784073600
FIRE = ("fuego_rapido", "fuego_lento")
NO_FIRE = ("niebla", "polvo_tractor", "sol_directo")
EPS = (0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7)
EPS_HIGH = (0.8, 0.9, 0.95, 0.98)
EPS_BAD = (0.5, 0.8, 1.0)
EPS_GOOD = 0.05
ORIGIN = 496  # ignition node (alias N3)
_CACHE = {}


def grid_xy(node_id):
    idx = node_id - 1
    return idx % 32, idx // 32


def zone_nodes(name):
    """Nodes of the 'hill' zone, in the 32x32 grid around the ignition node."""
    ox, oy = grid_xy(ORIGIN)

    def inside(n):
        x, y = grid_xy(n)
        if name == "origen":
            return abs(x - ox) <= 1 and abs(y - oy) <= 1
        if name == "oeste":
            return x - ox in (-3, -2)
        if name == "este":
            return x - ox in (2, 3)
        raise ValueError(name)

    return inside


def load(name):
    if name not in _CACHE:
        with (SCEN / f"{name}.jsonl").open(encoding="utf-8") as f:
            msgs = [json.loads(line) for line in f]
        truth = json.loads((SCEN / f"{name}_verdad.json").read_text(encoding="utf-8"))
        _CACHE[name] = (msgs, EPOCH + truth["t0_s"])
    return _CACHE[name]


def drop(messages, p_of_node, seed):
    rng = random.Random(seed)
    return [m for m in messages if rng.random() >= p_of_node(m["id"])]


def replay(messages, mode):
    engine = Engine(mode=mode)
    first, count = None, 0
    for raw in messages:
        msg = adapt(raw, run="loss-study")
        topic = SOS if msg["type"] == "sos" else READINGS + msg["node_id"]
        _, produced = engine.handle(topic, msg)
        for ev in produced:
            if ev["decision"] == "suspected_fire":
                count += 1
                if first is None:
                    first = datetime.fromisoformat(ev["reading_timestamp"]).timestamp()
    return first, count


def p_function(design, eps):
    if design == "iid":
        return lambda n: eps
    zone, eps_bad = design, eps
    inside = zone_nodes(zone)
    return lambda n: eps_bad if inside(n) else EPS_GOOD


def mean_loss(messages, p_of_node):
    return sum(p_of_node(m["id"]) for m in messages) / len(messages)


def one(job):
    scenario, mode, design, eps, seed = job
    msgs, onset = load(scenario)
    p = p_function(design, eps)
    kept = drop(msgs, p, seed)
    first, count = replay(kept, mode)
    fire = scenario in FIRE
    delay = None if first is None else round(first - onset, 1)
    return dict(
        scenario=scenario, mode=mode, design=design, eps=eps, seed=seed,
        sent=len(msgs), kept=len(kept), loss_real=round(1 - len(kept) / len(msgs), 4),
        detected=int(first is not None and delay >= 0) if fire else "",
        early_alarm=int(first is not None and delay < 0) if fire else "",
        delay_s=delay if fire and delay is not None and delay >= 0 else "",
        suspected_events=count,
        false_alarm=int(count > 0) if not fire else "",
    )


def jobs_a1(seeds):
    for s in range(seeds):
        for eps in EPS:
            for mode in ("ml", "rules"):
                for sc in FIRE + NO_FIRE:
                    yield sc, mode, "iid", eps, s


def jobs_a1x(seeds):
    """Extreme independent loss on fire scenarios, to find where detection breaks."""
    for s in range(seeds):
        for eps in EPS_HIGH:
            for mode in ("ml", "rules"):
                for sc in FIRE:
                    yield sc, mode, "iid", eps, s


def jobs_a2(seeds):
    """Hill zones plus an iid control with the same mean loss."""
    for s in range(seeds):
        for sc in FIRE:
            msgs, _ = load(sc)
            for zone in ("origen", "oeste", "este"):
                for eb in EPS_BAD:
                    ctrl = round(mean_loss(msgs, p_function(zone, eb)), 4)
                    yield sc, "ml", zone, eb, s
                    yield sc, "ml", f"control_{zone}", ctrl, s


def one_wrapper(job):
    sc, mode, design, eps, seed = job
    if design.startswith("control_"):
        row = one((sc, mode, "iid", eps, seed))
        row["design"] = design
        return row
    return one(job)


def summarize(rows):
    keys = sorted({(r["scenario"], r["mode"], r["design"], r["eps"]) for r in rows},
                  key=lambda k: (k[0], k[1], k[2], k[3]))
    out = []
    for k in keys:
        grp = [r for r in rows if (r["scenario"], r["mode"], r["design"], r["eps"]) == k]
        fire = k[0] in FIRE
        delays = [r["delay_s"] for r in grp if r["delay_s"] != ""]
        row = dict(scenario=k[0], mode=k[1], design=k[2], eps=k[3], runs=len(grp),
                   loss_real=round(statistics.mean(r["loss_real"] for r in grp), 4))
        if fire:
            row["recall"] = round(sum(r["detected"] for r in grp) / len(grp), 3)
            row["early_alarm_rate"] = round(sum(r["early_alarm"] for r in grp) / len(grp), 3)
            row["delay_median_s"] = round(statistics.median(delays), 1) if delays else ""
            row["delay_max_s"] = round(max(delays), 1) if delays else ""
        else:
            row["false_alarm_rate"] = round(sum(r["false_alarm"] for r in grp) / len(grp), 3)
        out.append(row)
    return out


def write_csv(path, rows):
    names = []
    for r in rows:
        for k in r:
            if k not in names:
                names.append(k)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=names)
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--study", choices=["a1", "a1x", "a2"], required=True)
    p.add_argument("--seeds", type=int, default=15)
    p.add_argument("--workers", type=int, default=2)
    a = p.parse_args()
    jobs = list({"a1": jobs_a1, "a1x": jobs_a1x, "a2": jobs_a2}[a.study](a.seeds))
    with Pool(a.workers) as pool:
        rows = pool.map(one_wrapper, jobs, chunksize=4)
    out = ROOT / "resultados"
    write_csv(out / f"perdidas_{a.study}_runs.csv", rows)
    write_csv(out / f"perdidas_{a.study}_resumen.csv", summarize(rows))
    print(f"{len(rows)} runs -> perdidas_{a.study}_resumen.csv")


if __name__ == "__main__":
    main()
