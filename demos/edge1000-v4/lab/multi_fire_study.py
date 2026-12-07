"""Offline P8: evaluate independent foci, expanded support and node destruction."""
import argparse
import hashlib
import json
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from data.scenarios import generador as g
from edge.logic import Engine, READINGS
from edge.model import Forest, ROOT
from lab.fleet import fleet, fire_fields, STRESS_SCENES
from cloud.incidents import group_suspected_fire
from lab.paired_detector_study import write_csv

SEEDS = (42, 43, 44)
CYCLES = 180
PERIOD = 10
T0 = g.BASE_MS/1000 + g.S(14)


def study(forest, scene, seed, out):
    rid=f"p8-{scene}-{seed}"
    engine=Engine(forest)
    supports={center:set(info) for center,info,_ in fire_fields(scene)}
    counts=Counter()
    last={}
    silence={}
    events=[]
    health=[]
    start=time.monotonic()
    for _,msg in fleet(1000,CYCLES,PERIOD,seed,scene,rid):
        n=int(msg["node_id"][5:])
        counts[n]+=1
        last[n]=datetime.fromisoformat(msg["timestamp"]).timestamp()
        _,produced=engine.handle(READINGS+msg["node_id"],msg)
        for e in produced:
            if e["decision"]=="suspected_fire":
                events.append(e)
            elif e["decision"]=="node_health":
                health.append(e)
                if e.get("health")=="FALLO" and e.get("reason")=="silence":
                    silence.setdefault(int(e["node_id"][5:]),datetime.fromisoformat(
                        e["reading_timestamp"]).timestamp())
    if engine.accepted!=sum(counts.values()) or engine.rejected_order or engine.gaps:
        raise AssertionError("Unexpected local replay accounting")
    if len(counts)!=1000:
        raise AssertionError("Missing initial nodes")
    destroyed={n for n in counts if counts[n]<CYCLES}
    if not destroyed<=set().union(*supports.values()):
        raise AssertionError("Missing samples outside fire support")
    end=max(last.values())
    eligible={n for n in destroyed if end-last[n]>50}
    grouped=group_suspected_fire(events)
    focus=[]
    for center,nodes in supports.items():
        relevant=[e for e in events if int(e["node_id"][5:]) in nodes]
        delays=[datetime.fromisoformat(e["reading_timestamp"]).timestamp()-T0 for e in relevant]
        focus.append(dict(center=center,support_nodes=len(nodes),
                          first_suspicion_s=min(delays) if delays else None,
                          alarm_nodes=len({e["node_id"] for e in relevant}),
                          destroyed_nodes=len(nodes&destroyed),
                          silent_nodes=len(nodes&silence.keys())))
    membership=[]
    for inc in grouped:
        ns={int(s["node"][5:]) for s in inc["timeline"]}
        membership.append(dict(incident_id=inc["incident_id"],
                               centers=[c for c,s in supports.items() if s&ns],
                               alarm_nodes=len(ns)))
    out.joinpath(rid+".json").write_text(json.dumps(dict(
        run_id=rid,focus=focus,incidents=grouped,membership=membership,
        destroyed_nodes=sorted(destroyed),silence_events=health,
        node_details=[dict(node=n,readings=counts[n],last_sample_s=last[n]-T0,
                        silence_s=silence[n]-T0 if n in silence else None)
                        for n in sorted(counts)]),indent=2),encoding="utf-8")
    row=dict(scene=scene,seed=seed,run_id=rid,expected_foci=len(supports),
             foci_with_suspicion=sum(f["first_suspicion_s"] is not None
                                    and f["first_suspicion_s"]>=0 for f in focus),
             premature=sum(datetime.fromisoformat(e["reading_timestamp"]).timestamp()<T0 for e in events),
             incidents=len(grouped),merged_incidents=sum(len(m["centers"])>1 for m in membership),
             incidents_outside_support=sum(not m["centers"] for m in membership),
             accepted=engine.accepted,missing_by_destruction=1000*CYCLES-engine.accepted,
             destroyed_nodes=len(destroyed),silence_nodes=len(silence),
             destroyed_eligible=len(eligible),eligible_silence_detected=len(eligible&silence.keys()),
             silence_other=len(silence.keys()-destroyed),elapsed_s=time.monotonic()-start)
    print(json.dumps(row),flush=True)
    return row


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--smoke",action="store_true")
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    forest=Forest()
    if forest.version!="rf-a288fc78989a":
        raise RuntimeError("Unexpected model")
    rows=[study(forest,s,k,args.out) for k in (SEEDS[:1] if args.smoke else SEEDS)
          for s in STRESS_SCENES]
    write_csv(args.out/"summary.csv",rows)
    args.out.joinpath("meta.json").write_text(json.dumps(dict(
        model=forest.version,model_sha256=hashlib.sha256((ROOT/"models/forest.json").read_bytes()).hexdigest(),
        seeds=list(SEEDS[:1] if args.smoke else SEEDS),cycles=CYCLES,period_s=PERIOD,
        start_relative_to_ignition_s=-50,scene_count=len(rows)),indent=2),encoding="utf-8")


if __name__=="__main__":
    main()
