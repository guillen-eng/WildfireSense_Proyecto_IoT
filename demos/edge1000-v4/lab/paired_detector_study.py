"""P4: paired detector ablation and temporal sampling sensitivity (offline)."""
import argparse
import csv
import hashlib
import json
import platform
import statistics
import time
from collections import Counter
from pathlib import Path

from edge.logic import DetectionPolicy, Engine, checked_node
from edge.model import Forest, ROOT
from .episodes import make_scene, SCENES, PERIOD

SEEDS = tuple(range(201, 231))
PERIODS = (10, 30, 60, 120)
DEADLINES = (300, 900, 1800)
GATES = {"v4": (18.0, .36), "historic": (35.5, .30)}


class RuleScore:
    """Same rule predicate as Engine(mode='rules'), exposed as a binary score.

    Only offline: the engine's existing ML branch then applies identical
    particulate gates, filters, health, persistence and neighbour logic.
    """
    version = "offline-rules"

    def predict(self, x):
        return "rules", float(x[5] < 90 or x[4] > 1.5)


def engine_for(forest, method, gate):
    pm, fraction = GATES[gate]
    policy = DetectionPolicy(min_pm25=pm, min_fine_fraction=fraction)
    return Engine(forest if method == "rf" else RuleScore(),
                  mode="ml", policy=policy)


def sample_rows(rows, period):
    if period < PERIOD or period % PERIOD:
        raise ValueError("Only integer multiples of the source period are supported")
    stride = period // PERIOD
    counts = Counter()
    for row in rows:
        node = row[0]
        index = counts[node]
        counts[node] += 1
        if index % stride == 0:
            yield row


def replay(engine, rows, t0, period):
    counts, decisions = Counter(), []
    start_cpu = time.process_time_ns()
    for n, t, values, _label in rows:
        counts[n] += 1
        _, events = engine.evaluate("p4", checked_node(n), "a",
                                    counts[n], t, values, period=period)
        for e in events:
            if e["decision"] == "suspected_fire":
                decisions.append((n, t, e.get("neighbour")))
    cpu_ns = time.process_time_ns() - start_cpu
    if engine.accepted != len(rows) or engine.rejected_order or engine.gaps:
        raise RuntimeError("Unexpected replay accounting")
    pre = sum(t < t0 for _, t, _ in decisions)
    post = [t - t0 for _, t, _ in decisions if t >= t0]
    return dict(readings=len(rows), pre_alerts=pre, post_alerts=len(post),
                delay_s=min(post) if post else None,
                cpu_us_per_reading=cpu_ns / 1000 / max(1, len(rows))), decisions


def summarize(rows):
    fire = [r for r in rows if r["scene"].endswith("_fire")]
    neg = [r for r in rows if not r["scene"].endswith("_fire")]
    clean = [r for r in fire if not r["pre_alerts"] and r["delay_s"] is not None]
    delays = [r["delay_s"] for r in clean]
    return dict(fire_episodes=len(fire), negative_episodes=len(neg),
                detected_post=sum(r["delay_s"] is not None for r in fire),
                premature_fire_episodes=sum(r["pre_alerts"] > 0 for r in fire),
                clean_detected=len(clean),
                clean_recall=len(clean) / len(fire) if fire else None,
                false_positive_episodes=sum(bool(r["pre_alerts"] or r["post_alerts"]) for r in neg),
                median_clean_delay_s=statistics.median(delays) if delays else None,
                mean_clean_delay_s=statistics.mean(delays) if delays else None,
                readings=sum(r["readings"] for r in rows),
                median_episode_cpu_us_per_reading=statistics.median(r["cpu_us_per_reading"] for r in rows),
                clean_detected_by_s={str(d): sum(v <= d for v in delays) for d in DEADLINES})


def paired(rows, left, right, key):
    a = {key(r): r for r in left}
    b = {key(r): r for r in right}
    if set(a) != set(b):
        raise RuntimeError("Unpaired conditions")
    firekeys = [k for k in a if a[k]["scene"].endswith("_fire")]
    negkeys = [k for k in a if not a[k]["scene"].endswith("_fire")]
    def clean(r):
        return not r["pre_alerts"] and r["delay_s"] is not None
    def false(r):
        return bool(r["pre_alerts"] or r["post_alerts"])
    both = [k for k in firekeys if clean(a[k]) and clean(b[k])]
    deltas = [a[k]["delay_s"] - b[k]["delay_s"] for k in both]
    return dict(fire_pairs=len(firekeys),
                left_only_clean=sum(clean(a[k]) and not clean(b[k]) for k in firekeys),
                right_only_clean=sum(clean(b[k]) and not clean(a[k]) for k in firekeys),
                both_clean=len(both),
                neither_clean=sum(not clean(a[k]) and not clean(b[k]) for k in firekeys),
                median_paired_delay_left_minus_right_s=statistics.median(deltas) if deltas else None,
                negative_pairs=len(negkeys),
                left_only_false=sum(false(a[k]) and not false(b[k]) for k in negkeys),
                right_only_false=sum(false(b[k]) and not false(a[k]) for k in negkeys))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(out, seeds):
    out.mkdir(parents=True, exist_ok=True)
    forest = Forest()
    if forest.version != "rf-a288fc78989a":
        raise RuntimeError("Unexpected active baseline model")
    records, checks = [], 0
    start = time.monotonic()
    for seed in seeds:
        for scene in SCENES:
            source, _, t0 = make_scene(seed, scene)
            rows = list(source)
            # Four paired cells at 10s; V4 RF at additional periods.
            cases = [(m, g, 10) for m in ("rf", "rules") for g in GATES]
            cases += [("rf", "v4", p) for p in PERIODS[1:]]
            # Rotate execution order to reduce systematic CPU order effects.
            shift = (seed + SCENES.index(scene)) % len(cases)
            for method, gate, period in cases[shift:] + cases[:shift]:
                selected = list(sample_rows(rows, period))
                result, decisions = replay(engine_for(forest, method, gate),
                                           selected, t0, period)
                if method == "rules" and gate == "historic":
                    # Validate adapter against unmodified historical rules.
                    _, historical = replay(Engine(forest, mode="rules"),
                                            selected, t0, period)
                    if decisions != historical:
                        raise AssertionError("Rule adapter changes historical alarms")
                    checks += 1
                records.append(dict(seed=seed, scene=scene, method=method,
                                    gate=gate, period_s=period, **result))
        print(f"seed {seed}: {len(records)} cells", flush=True)
    write_csv(out / "episodes.csv", records)
    groups = {}
    for method, gate, period in sorted({(r["method"], r["gate"], r["period_s"]) for r in records}):
        rr = [r for r in records if (r["method"], r["gate"], r["period_s"]) == (method, gate, period)]
        groups[f"{method}_{gate}_{period}"] = summarize(rr)
    def select(m, g, p):
        return [r for r in records if (r["method"], r["gate"], r["period_s"]) == (m, g, p)]
    key = lambda r: (r["seed"], r["scene"])
    comparisons = {f"rf_minus_rules_{g}": paired(records, select("rf", g, 10),
                   select("rules", g, 10), key) for g in GATES}
    comparisons.update({f"rf_v4_{p}_minus_10": paired(records, select("rf", "v4", p),
                        select("rf", "v4", 10), key) for p in PERIODS[1:]})
    report = dict(model=forest.version, model_sha256=hashlib.sha256(
                  (ROOT / "models/forest.json").read_bytes()).hexdigest(),
                  seeds=list(seeds), scenes=list(SCENES), source_period_s=PERIOD,
                  cells=len(records), historical_rule_equivalence_checks=checks,
                  python=platform.python_version(), platform=platform.platform(),
                  elapsed_s=time.monotonic()-start, groups=groups,
                  paired_comparisons=comparisons)
    (out / "summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true", help="One seed only; not full results")
    args = parser.parse_args()
    run(args.out, SEEDS[:1] if args.smoke else SEEDS)
