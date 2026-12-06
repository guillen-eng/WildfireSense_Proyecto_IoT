"""Paired 2x2 sensitivity study; frozen V4; no real-fire validation."""
import argparse
import csv
import hashlib
import json
import math
import platform
import random
import statistics
import time
from collections import Counter
from pathlib import Path

from edge.logic import Engine
from edge.model import Forest, ROOT
from .episodes import make_scene, SCENES
from .evaluate import update_counts

DESIGNS = (("A_original", False, False), ("B_pm", True, False),
           ("C_climate", False, True), ("D_joint", True, True))
SEEDS = range(1501, 1531)
CLIMATE_SHA = "e2d76db43daf2653802146aad35a6ac62eac9429c4193acc014b269e7812ea1b"
MADRID_SHA = "7b6b5ab45beec348eb2a32c765d91e50351c5af5849c247e304306b6ca6f40d1"


def load_climate(path):
    import numpy as np
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CLIMATE_SHA:
        raise ValueError("Unexpected climate artifact checksum")
    d = json.loads(raw)
    if len(d["sites"]) != 1:
        raise ValueError("Expected the single eligible RESISTO site")
    site, s = next(iter(d["sites"].items()))
    c = np.asarray(s["coefficients"], dtype=float)
    r = np.asarray(s["residual_pairs"], dtype=float)
    if c.shape != (3, 2) or r.shape != (s["train_hours"], 2) or not np.isfinite(c).all() or not np.isfinite(r).all():
        raise ValueError("Invalid climate parameters")
    return site, c.tolist(), r.tolist()


def climate_function(coefficients, residual):
    # One paired weather offset per episode/seed, NOT white noise at 10 s.
    # This replaces the original t_bias/rh_bias rather than adding a second bias.
    def evaluate(seconds):
        a = 2 * math.pi * seconds / 86400
        s, c = math.sin(a), math.cos(a)
        t, rh = [coefficients[0][i] + coefficients[1][i]*s + coefficients[2][i]*c + residual[i] for i in (0, 1)]
        return t, min(100, max(0, rh))
    return evaluate


def summarize(rows):
    out = {}
    for design, _, _ in DESIGNS:
        g = [r for r in rows if r["design"] == design]
        fire = [r for r in g if r["scenario"].endswith("_fire")]
        neg = [r for r in g if not r["scenario"].endswith("_fire")]
        post = [r for r in fire if r["fire_delay_s"] is not None]
        clean = [r for r in post if r["alerts_before_onset"] == 0]
        false = [r for r in neg if r["fire_delay_s"] is not None or r["alerts_before_onset"] > 0]
        out[design] = dict(fires=len(fire), detected=len(post), clean_detected=len(clean),
                           pre_ignition_episodes=sum(r["alerts_before_onset"] > 0 for r in fire),
                           negatives=len(neg), false_positive_episodes=len(false),
                           median_clean_delay_s=statistics.median(r["fire_delay_s"] for r in clean) if clean else None,
                           median_post_delay_s=statistics.median(r["fire_delay_s"] for r in post) if post else None,
                           false_by_scene=dict(Counter(r["scenario"] for r in false)),
                           missed_by_scene=dict(Counter(r["scenario"] for r in fire if r["fire_delay_s"] is None)))
    return out


def run(archive, climate_path, out, seeds=SEEDS):
    import numpy as np
    import pandas as pd
    import scipy
    from .background_study import pairs
    start = time.perf_counter()
    out.mkdir(parents=True, exist_ok=True)
    w, sha = pairs(archive)
    if sha != MADRID_SHA:
        raise ValueError("Unexpected Madrid member checksum")
    pool = list(w[w.ANO.eq(2025)][["pm25", "pm10"]].itertuples(index=False, name=None))
    site, coefficients, residuals = load_climate(climate_path)
    forest = Forest()
    rows = []
    for seed in seeds:
        pm = tuple(float(v) for v in random.Random(seed+81000).choice(pool))
        residual = random.Random(seed+82000).choice(residuals)
        climate = climate_function(coefficients, residual)
        for scene in SCENES:
            for design, use_pm, use_climate in DESIGNS:
                stream, _, t0 = make_scene(seed, scene, pm_background=pm if use_pm else None,
                                           climate=climate if use_climate else None)
                result = []
                update_counts(result, Counter(), scene, seed, t0, {"ml": Engine(forest,"ml")}, stream)
                rows.append(dict(design=design, reference_pm25=pm[0], reference_pm10=pm[1],
                                 residual_T=residual[0], residual_RH=residual[1], **result[0]))
        print(f"seed {seed} complete", flush=True)
    with (out/"joint_runs.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    summary = dict(model=forest.version, model_sha256=hashlib.sha256((ROOT/"models/forest.json").read_bytes()).hexdigest(),
                   madrid_sha256=sha, climate_sha256=CLIMATE_SHA, site=site, seeds=list(seeds),
                   execution_count=len(rows), python=platform.python_version(), numpy=np.__version__,
                   pandas=pd.__version__, scipy=scipy.__version__, elapsed_s=round(time.perf_counter()-start, 3),
                   detector=summarize(rows))
    (out/"joint_summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path); p.add_argument("climate", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(); run(a.archive, a.climate, a.out)
