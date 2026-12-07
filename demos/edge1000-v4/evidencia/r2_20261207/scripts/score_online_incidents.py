#!/usr/bin/env python3
"""Score existing P3 incident API response. Never invent missing events.
Usage: python scripts/score_online_incidents.py incidents_p3.json --run NEW_ID
Default four run IDs are the archived P3 campaign. Add matched control with --run.
The API must include every selected run; missing API records are flagged, not assumed misses.
"""
import argparse,csv,json,sys
from datetime import datetime,timezone
from pathlib import Path
BASE_IDS=['2df90086ffd2','f6f627b14689','f4a5d52089b6','464f40b05584']
# Generator base 1784073600000 ms, ignition g.S(14) seconds after midnight.
T0=1784073600+14*3600

def timestamp(s):
    d=datetime.fromisoformat(s.replace('Z','+00:00'))
    if d.tzinfo is None: raise ValueError('Expected timezone-aware UTC timestamp')
    return d.timestamp()

def score(doc,ids):
    inc=doc['incidents'] if isinstance(doc,dict) else doc
    for run in ids:
        group=[i for i in inc if i.get('run_id')==run]
        # Multiple incident groups may have both pre- and post-ignition events.
        event_times=sorted({timestamp(e['first_alarm']) for i in group for e in i.get('timeline',[]) if e.get('first_alarm')})
        post=[t for t in event_times if t>=T0]
        pre=[t for t in event_times if t<T0]
        yield dict(run_id=run,incident_groups=len(group),distinct_first_alarm_times=len(event_times),
                   pre_ignition=bool(pre) if event_times else None,first_post_ignition_s=round(post[0]-T0,3) if post else None,
                   first_alarm_s=round(event_times[0]-T0,3) if event_times else None,
                   status='incident_records_available' if event_times else 'no_records_in_export_verify_completeness')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('json',type=Path);p.add_argument('--run',action='append',default=[]);p.add_argument('--out',type=Path);a=p.parse_args()
    doc=json.loads(a.json.read_text(encoding='utf-8-sig'));rows=list(score(doc,BASE_IDS+a.run))
    if a.out:
        with a.out.open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps(rows,indent=2))
    print('TTD uses first_alarm entries in the incident timelines; verify that all incidents were exported.',file=sys.stderr)
