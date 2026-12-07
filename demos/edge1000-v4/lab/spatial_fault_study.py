"""P6/P7: offline spatial deployment and sensor fault sensitivity."""
import argparse
import hashlib
import json
import math
import random
import statistics
import time
from collections import Counter
from pathlib import Path

from data.scenarios import generador as g
from edge.logic import Engine, checked_node, neighbours
from edge.model import Forest, ROOT
from .episodes import make_scene, SCENES
from .paired_detector_study import replay, summarize, write_csv

GEO_SEEDS = tuple(range(2401, 2407))
FAULT_SEEDS = tuple(range(2501, 2513))
ORIGINS = (g.N3, g.nid(8, 8), g.nid(23, 23))
SIZES = (9, 49, 400, 1000)
FAULTS = ("baseline", "freeze", "noise", "bias", "drift", "spikes", "saturation")
NODES = tuple(range(1, 1001))
PERIOD = 10
CYCLES = 48


def layouts():
    # Fixed pitch: nested coverage centred on the nominal deployment centre.
    centred = sorted(NODES, key=lambda n: (g.dist(n, g.N3), n))
    # Fixed candidate footprint: nested, deterministic maximin thinning.
    # This retains the original coordinates and avoids fabricating new samples.
    chosen = [min(NODES)]
    remaining = set(NODES) - set(chosen)
    distances = {n: g.dist(n, chosen[0]) for n in remaining}
    while len(chosen) < len(NODES):
        n = max(remaining, key=lambda x: (distances[x], -x))
        chosen.append(n)
        remaining.remove(n)
        for k in remaining:
            distances[k] = min(distances[k], g.dist(k, n))
    result = {}
    for size in SIZES:
        result[f"coverage_{size}"] = set(centred[:size])
        if size != 1000:
            result[f"footprint_{size}"] = set(chosen[:size])
    return result


def spatial_source(seed, origin, scene):
    # Same environmental equations and sensor noise as lab.fleet.
    # Translate the original 7x7 fire support to a different hotspot.
    t0 = g.S(14)
    info, fire = g.fire_model(20, 3, 500, 8.4, .8, t0, "fast")
    ox, oy = g.pos(origin)
    cx, cy = g.pos(g.N3)
    phases = []
    for n in NODES:
        rng = random.Random(seed * 10000 + n)
        phase, offset, bias = rng.uniform(0, PERIOD), rng.gauss(0, 1.2), rng.gauss(0, .3)
        x, y = g.pos(n)
        dx, dy = x-ox, y-oy
        rel = g.nid(cx+dx, cy+dy) if abs(dx)<=3 and abs(dy)<=3 else None
        phases.append((phase, n, rng, offset, bias, rel))
    phases.sort()
    rows = []
    for k in range(CYCLES):
        for phase,n,rng,offset,bias,rel in phases:
            t = t0-50+k*PERIOD+phase
            val = fire(rel,t) if scene=="fast_fire" and rel in info else {}
            if val.get("dead"):
                continue
            fine = g.meas_pm(rng, 8+offset+val.get("pm25_exc",0))
            coarse = max(fine,g.meas_pm(rng,16+offset*2+val.get("pm10_exc",0)))
            values = (round(fine,1),round(coarse,1),
                      round(g.Tdiurnal(t)+bias+val.get("dT",0)+rng.gauss(0,.25),2),
                      round(min(100,max(0,g.RHdiurnal(t)+rng.gauss(0,1))),1))
            rows.append((n,g.BASE_MS/1000+t,values,None))
    return rows,g.BASE_MS/1000+t0


def geometry(forest, seeds):
    configurations = layouts()
    rows = []
    for i,seed in enumerate(seeds):
        origin = ORIGINS[i%len(ORIGINS)]
        for scene in ("normal","fast_fire"):
            source,t0 = spatial_source(seed,origin,scene)
            for name,ids in configurations.items():
                selected = [r for r in source if r[0] in ids]
                result,_ = replay(Engine(forest),selected,t0,PERIOD)
                nodes = {checked_node(n) for n in ids}
                degrees = [sum(k in nodes for k in neighbours(n)) for n in nodes]
                xy = [g.pos(n) for n in ids]
                width = (max(x for x,y in xy)-min(x for x,y in xy))*g.PITCH
                height = (max(y for x,y in xy)-min(y for x,y in xy))*g.PITCH
                area_km2 = width*height/1e6
                rows.append(dict(seed=seed,scene=scene,origin=origin,layout=name,
                                 nodes=len(ids),pitch_m=g.PITCH,extent_x_m=width,
                                 extent_y_m=height,bbox_km2=area_km2,
                                 nodes_per_bbox_km2=len(ids)/area_km2 if area_km2 else None,
                                 nearest_ignition_m=min(g.dist(n,origin) for n in ids),
                                 origin_in_layout=origin in ids,
                                 nodes_in_fire_support=sum(abs(g.pos(n)[0]-g.pos(origin)[0])<=3
                                     and abs(g.pos(n)[1]-g.pos(origin)[1])<=3 for n in ids),
                                 edges=sum(degrees)//2,isolated=sum(d==0 for d in degrees),
                                 **result))
        print(f"geometry seed {seed}: {len(rows)} cells",flush=True)
    return rows


def corrupt(source, targets, t0, mode, seed):
    rng = {n:random.Random(seed*100003+n) for n in targets}
    previous = {}
    for n,t,v,label in source:
        elapsed = t-t0
        if n not in targets or elapsed<0:
            previous[n]=v
            yield n,t,v,label
            continue
        a,b,c,d=v
        if mode=="freeze" and elapsed<300:
            yield n,t,previous.get(n,v),label
            continue
        if 0<=elapsed<600:
            r=rng[n]
            if mode=="noise":
                # Added independent nominal noise: combined nominal SD ~4x.
                # Not exactly 4x at high PM because the source is heteroscedastic.
                a+=r.gauss(0,4*math.sqrt(15));b+=r.gauss(0,4*math.sqrt(15))
                c+=r.gauss(0,.25*math.sqrt(15));d+=r.gauss(0,math.sqrt(15))
            elif mode=="bias":
                a+=20;b+=25
            elif mode=="drift":
                a+=20*elapsed/600;b+=25*elapsed/600
            elif mode=="spikes" and r.random()<.05:
                a+=100;b+=120
            elif mode=="saturation":
                a=min(a,100);b=min(b,100)
        a=min(1000,max(0,a));b=min(1000,max(a,b));d=min(100,max(0,d))
        yield n,t,(round(a,1),round(b,1),round(c,2),round(d,1)),label


def fault_replay(forest, source, targets, t0, mode, seed):
    engine=Engine(forest)
    counts, decisions, flagged, flagged_other = Counter(), [], set(), set()
    changed = 0
    start=time.process_time_ns()
    for original,row in zip(source,corrupt(source,targets,t0,mode,seed),strict=True):
        n,t,v,_=row
        changed+=v!=original[2]
        counts[n]+=1
        _,events=engine.evaluate("fault",checked_node(n),"a",counts[n],t,v,period=PERIOD)
        for e in events:
            if e["decision"]=="suspected_fire":
                decisions.append(t)
            if (e["decision"]=="node_health" and e.get("health")=="SOSPECHOSO"
                    and t0<=t<t0+(300 if mode=="freeze" else 600)):
                i=int(e["node_id"][5:])
                (flagged if i in targets else flagged_other).add(i)
    if engine.accepted!=len(source) or engine.rejected_order or engine.gaps:
        raise RuntimeError("Unexpected fault replay accounting")
    post=[t-t0 for t in decisions if t>=t0]
    return dict(readings=len(source),pre_alerts=sum(t<t0 for t in decisions),
                post_alerts=len(post),delay_s=min(post) if post else None,
                cpu_us_per_reading=(time.process_time_ns()-start)/1000/max(1,len(source)),
                changed_readings=changed,targets=len(targets),
                targets_suspect=len(flagged),other_nodes_suspect=len(flagged_other))


def faults(forest,seeds):
    rows=[]
    for seed in seeds:
        for scene in SCENES:
            source,nodes,t0=make_scene(seed,scene)
            source=list(source)
            # Same 2 of 5 sensor positions for all fault variants of the episode.
            targets={nodes[0],nodes[1]}
            for mode in FAULTS:
                result=fault_replay(forest,source,targets,t0,mode,seed)
                if mode=="baseline" and result["changed_readings"]:
                    raise AssertionError("Baseline changed source readings")
                rows.append(dict(seed=seed,scene=scene,mode=mode,
                                 target_ids=";".join(map(str,sorted(targets))),**result))
        print(f"fault seed {seed}: {len(rows)} cells",flush=True)
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--smoke",action="store_true")
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    forest=Forest()
    if forest.version!="rf-a288fc78989a":
        raise RuntimeError("Unexpected baseline model")
    start=time.monotonic()
    gs=GEO_SEEDS[:1] if args.smoke else GEO_SEEDS
    fs=FAULT_SEEDS[:1] if args.smoke else FAULT_SEEDS
    geo=geometry(forest,gs)
    write_csv(args.out/"geometry.csv",geo)
    fault=faults(forest,fs)
    write_csv(args.out/"faults.csv",fault)
    report=dict(model=forest.version,model_sha256=hashlib.sha256(
        (ROOT/"models/forest.json").read_bytes()).hexdigest(),
        geometry_seeds=list(gs),fault_seeds=list(fs),geometry_cells=len(geo),
        fault_cells=len(fault),geometry={},faults={},elapsed_s=time.monotonic()-start)
    for name in sorted({r["layout"] for r in geo}):
        rr=[r for r in geo if r["layout"]==name]
        report["geometry"][name]=summarize(rr)
    for mode in FAULTS:
        rr=[r for r in fault if r["mode"]==mode]
        report["faults"][mode]=dict(**summarize(rr),
            changed_readings=sum(r["changed_readings"] for r in rr),
            targets_suspect=sum(r["targets_suspect"] for r in rr),
            other_nodes_suspect=sum(r["other_nodes_suspect"] for r in rr))
    (args.out/"summary.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
