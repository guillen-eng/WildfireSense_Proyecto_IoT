"""Experimental mixed-background RF; never writes the deployed model."""
import argparse
import csv
import hashlib
import json
import platform
import random
import time
from collections import Counter
from pathlib import Path

from edge.features import Filters, NAMES
from edge.logic import Engine
from edge.model import CLASSES, Forest, ROOT
from .episodes import make_scene, SCENES
from .evaluate import update_counts
from .joint_background_study import load_climate, climate_function, summarize, MADRID_SHA, CLIMATE_SHA

TRAIN = range(1701, 1725)
DEV = range(1751, 1761)
TEST = range(1801, 1821)
SIZES = (6, 12, 24)


def context(seed, pool, coefficients, residuals):
    pm = tuple(float(v) for v in random.Random(seed+81000).choice(pool))
    residual = random.Random(seed+82000).choice(residuals)
    return pm, climate_function(coefficients, residual)


def collect(seed, pm, climate, joint, cap):
    groups = {c: [] for c in CLASSES}
    for scene in SCENES:
        stream, nodes, _ = make_scene(seed, scene, pm_background=pm if joint else None,
                                      climate=climate if joint else None)
        filters = {n: Filters() for n in nodes}
        for n, t, v, label in stream:
            groups[label].append(filters[n].update(t, v))
    rng = random.Random(seed*37+int(joint))
    x, y = [], []
    for label, items in groups.items():
        chosen = rng.sample(items, min(cap, len(items)))
        x.extend(chosen); y.extend([label]*len(chosen))
    return x, y


def fit_model(x, y, seeds, name, out):
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier
    t = time.perf_counter()
    model = RandomForestClassifier(n_estimators=19, max_depth=8, min_samples_leaf=14,
                                   random_state=118, n_jobs=1, class_weight="balanced")
    model.fit(x, y)
    fit_s = time.perf_counter()-t
    assert tuple(model.classes_) == CLASSES
    trees = []
    for estimator in model.estimators_:
        tr = estimator.tree_
        nodes = []
        for i in range(tr.node_count):
            if tr.children_left[i] != -1:
                nodes.append([int(tr.feature[i]), float(tr.threshold[i]), int(tr.children_left[i]), int(tr.children_right[i])])
            else:
                weights = tr.value[i, 0]
                nodes.append((weights/weights.sum()).tolist())
        trees.append(nodes)
    payload = dict(features=NAMES, classes=CLASSES, trees=trees, training_rows=len(x),
                   train_seeds=list(seeds), study=name)
    payload["version"] = "rf-"+hashlib.sha256(json.dumps(payload,separators=(",",":")).encode()).hexdigest()[:12]
    path = out/(name+".json")
    path.write_text(json.dumps(payload,separators=(",",":")))
    forest = Forest(path)
    sample = np.asarray(x[::43], dtype=np.float32)
    for row, scores in zip(sample, model.predict_proba(sample)):
        cls, p = forest.predict(row.tolist())
        assert cls == CLASSES[int(scores.argmax())] and abs(p-scores[2]-scores[5]) < 1e-7
    return forest, dict(name=name, version=forest.version, rows=len(x), class_counts=dict(Counter(y)),
                        fit_s=round(fit_s,4), bytes=path.stat().st_size,
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def evaluate(forests, seeds, pool, coefficients, residuals, split):
    rows = []
    for seed in seeds:
        pm, climate = context(seed, pool, coefficients, residuals)
        for scene in SCENES:
            for design, joint in (("A_original",False),("D_joint",True)):
                # Identical samples for all models, with identical policy gates.
                stream, _, t0 = make_scene(seed, scene, pm_background=pm if joint else None,
                                            climate=climate if joint else None)
                data = list(stream)
                for name, forest in forests.items():
                    result = []
                    update_counts(result, Counter(), scene, seed, t0, {"ml": Engine(forest,"ml")}, data)
                    rows.append(dict(split=split, model=name, design=design, **result[0]))
        print(f"{split} seed {seed} complete", flush=True)
    return rows


def metrics(rows):
    result = {}
    for name in sorted({r["model"] for r in rows}):
        s = summarize([r for r in rows if r["model"]==name])
        result[name] = {k:s[k] for k in ("A_original","D_joint")}
    return result


def acceptance(test):
    a, d = test["deployed"]["A_original"], test["deployed"]["D_joint"]
    ca, cd = test["mixed24"]["A_original"], test["mixed24"]["D_joint"]
    gates = {"original_clean_recall_not_lower": ca["clean_detected"] >= a["clean_detected"],
             "original_false_episodes_not_higher": ca["false_positive_episodes"] <= a["false_positive_episodes"],
             "joint_clean_recall_improved": cd["clean_detected"] > d["clean_detected"],
             "joint_false_episodes_reduced": cd["false_positive_episodes"] < d["false_positive_episodes"],
             "joint_post_recall_not_lower": cd["detected"] >= d["detected"]}
    return dict(gates=gates, passed=all(gates.values()), deployment="not authorized; additional stress/latency/MQTT gates required")


def run(archive, climate_path, out):
    import numpy as np
    import pandas as pd
    import scipy
    import sklearn
    from .background_study import pairs
    started = time.perf_counter()
    out.mkdir(parents=True, exist_ok=True)
    w, sha = pairs(archive)
    if sha != MADRID_SHA: raise ValueError("Madrid checksum mismatch")
    pools = {year:list(w[w.ANO.eq(year)][["pm25","pm10"]].itertuples(index=False,name=None)) for year in (2025,2026)}
    site, coefficients, residuals = load_climate(climate_path)
    forests = {"deployed":Forest()}; training = []
    mixed_x, mixed_y, control_x, control_y = [], [], [], []
    for i, seed in enumerate(TRAIN,1):
        pm, climate = context(seed,pools[2025],coefficients,residuals)
        for joint in (False,True):
            x,y = collect(seed,pm,climate,joint,550)
            mixed_x.extend(x); mixed_y.extend(y)
        x,y = collect(seed,pm,climate,False,1100)
        control_x.extend(x); control_y.extend(y)
        if i in SIZES:
            name=f"mixed{i}"
            forests[name], info = fit_model(mixed_x,mixed_y,list(TRAIN)[:i],name,out)
            training.append(info); print(info,flush=True)
    forests["control24"],info = fit_model(control_x,control_y,TRAIN,"control24",out)
    training.append(info); print(info,flush=True)
    dev = evaluate(forests,DEV,pools[2025],coefficients,residuals,"development")
    # Fixed 24-seed candidate, no selection based on final test outcomes.
    test = evaluate({k:forests[k] for k in ("deployed","control24","mixed24")},TEST,pools[2026],coefficients,residuals,"reference")
    rows=dev+test
    with (out/"training_runs.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    result=dict(train_seeds=list(TRAIN),development_seeds=list(DEV),reference_seeds=list(TEST),
                training=training,development=metrics(dev),reference=metrics(test),
                source_sha256=sha,climate_sha256=CLIMATE_SHA,site=site,
                python=platform.python_version(),numpy=np.__version__,pandas=pd.__version__,
                scipy=scipy.__version__,sklearn=sklearn.__version__,elapsed_s=round(time.perf_counter()-started,3))
    result["acceptance"]=acceptance(result["reference"])
    (out/"training_summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path);p.add_argument("climate",type=Path);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();run(a.archive,a.climate,a.out)
