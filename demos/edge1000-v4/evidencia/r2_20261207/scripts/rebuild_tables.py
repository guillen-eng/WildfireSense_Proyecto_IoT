#!/usr/bin/env python3
"""Rebuild data/benchmarks.csv, loss_mqtt.csv and profiles.csv from supplied raw logs.
Original ZIP provenance is taken from source_manifest.csv, not inferred from run IDs.
"""
import csv,json
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'data'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(path,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
def cg(p):
    d={}
    for line in p.read_text(encoding='utf-8-sig').splitlines():
        v=line.split()
        if len(v)==2 and v[1].isdigit():d[v[0]]=int(v[1])
    return d
manifest={r['run_id']:r for r in csv.DictReader((D/'source_manifest.csv').open(encoding='utf-8'))}
rows=[];stages=[]
for rd in sorted((D/'raw').iterdir()):
    if not rd.is_dir():continue
    s,e,c=map(read,[rd/'simulator.json',rd/'edge_final.json',rd/'config.json']);b,a=s['stats_before'],s['stats_after'];loss=s.get('loss',{});dt=a['uptime_s']-b['uptime_s'];stale=dt<s['send_duration_s']-1
    rid=s['run_id'];r=dict(run_id=rid,source_archive=manifest[rid]['source_archive'],archive_sha256=manifest[rid]['archive_sha256'],commit=c.get('commit'),scene=s['source'],seed=c.get('seed'),speed=s['speed'],cycles=c['cycles'],period_s=s['period_s'],profile=c['profile'],evidence=c['evidence'],zones=c['zones'],generated=loss.get('generated',s['sent']),omitted=loss.get('omitted',0),published=s['sent'],received_snapshot=s['received'],accepted_final=e['readings'],pdr_final=e['readings']/s['sent'],delivery_total=e['readings']/loss.get('generated',s['sent']),loss_mode=loss.get('mode',''),loss_expected=loss.get('expected_omission_fraction'),loss_observed=loss.get('observed_omission_fraction'),zone_generated=loss.get('zone_generated'),zone_omitted=loss.get('zone_omitted'),rate=s['offered_msg_s'],send_s=s['send_duration_s'],cpu_interval_s=a['cpu_s']-b['cpu_s'],status_interval_s=dt,stale_status=stale,cpu_cores=None if stale else (a['cpu_s']-b['cpu_s'])/dt,processing_p95_ms=e['processing_p95_ms'],delivery_p95_ms=e['sender_to_decision_p95_ms'],rss_kib=e['peak_rss_kib_linux'])
    for key in ['in_publish_bytes','up_publish_bytes','gaps','send_errors','windows_cloud','windows_edge','zone_windows','zone_readings','evidence_batches','evidence_readings','backlog']:r[key]=e.get(key,0)
    for src,dst in [('environmental_risk','prealerts'),('suspected_fire','suspicions'),('sos_alert','sos'),('node_health','health')]:r[dst]=e.get(src,0)
    if (rd/'cpu_before.txt').exists() and (rd/'cpu_after_send.txt').exists():
        pre,post=cg(rd/'cpu_before.txt'),cg(rd/'cpu_after_send.txt')
        for k in ('usage_usec','nr_periods','nr_throttled','throttled_usec'):
            if k in pre and k in post:r[k+'_delta']=post[k]-pre[k]
    rows.append(r)
    for component,prof in [('simulator',s.get('simulator_profile')),('edge',read(rd/'edge_profile.json') if (rd/'edge_profile.json').exists() else None)]:
        if prof:
            for scope,v in [(rid,prof['runs'].get(rid,{})),('service',prof['service'])]:
                for stage,metrics in v.items():stages.append(dict(run_id=rid,component=component,scope=scope,stage=stage,**metrics))
for stage,v in read(D/'cloud_profile_session.json')['service'].items():stages.append(dict(run_id='',component='cloud',scope='session',stage=stage,**v))
write(D/'benchmarks.csv',rows);write(D/'loss_mqtt.csv',[r for r in rows if r['run_id'] in {'2df90086ffd2','27246b482568','f6f627b14689','f4a5d52089b6','464f40b05584'}]);write(D/'profiles.csv',stages)
print(f'{len(rows)} benchmark runs, {len(stages)} stage rows')
