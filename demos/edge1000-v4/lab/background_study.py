"""Offline sensitivity to measured urban PM backgrounds, not field validation."""
import argparse
import csv
import hashlib
import io
import json
import random
import statistics
import zipfile
from collections import Counter
from pathlib import Path

import pandas as pd
from scipy.stats import wasserstein_distance
from edge.logic import Engine
from edge.model import Forest
from .episodes import make_scene, SCENES
from .evaluate import update_counts

MEMBER = 'Dataset/201200-1-calidad-aire-horario-csv.csv'
SEEDS = range(1401, 1416)


def pairs(archive):
    with zipfile.ZipFile(archive) as z:
        raw = z.read(MEMBER)
    m = pd.read_csv(io.BytesIO(raw), sep=';')
    keys = ['PROVINCIA', 'MUNICIPIO', 'ESTACION', 'ANO', 'MES', 'DIA']
    m = m[m.MAGNITUD.isin([9, 10])]
    long = pd.concat([m[keys + ['MAGNITUD', f'H{h:02}', f'V{h:02}']].rename(columns={f'H{h:02}': 'value', f'V{h:02}': 'valid'}).assign(hour=h) for h in range(1, 25)], ignore_index=True)
    long['value'] = pd.to_numeric(long.value, errors='coerce')
    long = long[long.valid.eq('V') & long.value.ge(0) & long.value.lt(float('inf'))]
    key = keys + ['hour', 'MAGNITUD']
    long = long[~long.duplicated(key, keep=False)]
    w = long.pivot(index=key[:-1], columns='MAGNITUD', values='value').rename(columns={9:'pm25', 10:'pm10'}).reset_index().dropna(subset=['pm25','pm10'])
    w = w[w.MES.isin([6,7,8]) & w.pm10.gt(0) & w.pm25.le(w.pm10)]
    return w, hashlib.sha256(raw).hexdigest()


def describe(a):
    out = {'n': len(a), 'pearson': float(a.pm25.corr(a.pm10))}
    for key, x in [('pm25',a.pm25),('pm10',a.pm10),('fraction',a.pm25/a.pm10)]:
        out[key] = [float(x.quantile(q)) for q in (.05,.5,.95)]
    return out


def run(archive, out):
    out.mkdir(parents=True, exist_ok=True)
    w, sha = pairs(archive)
    dev = w[w.ANO.eq(2025)].reset_index(drop=True)
    ref = w[w.ANO.eq(2026)].reset_index(drop=True)
    if dev.empty or ref.empty:
        raise ValueError('Both summer years required')
    rng = random.Random(6811)
    pool = list(dev[['pm25','pm10']].itertuples(index=False,name=None))
    draw = pd.DataFrame([rng.choice(pool) for _ in range(10000)], columns=['pm25','pm10'])
    baseline = pd.DataFrame({'pm25':[rng.uniform(5,13) for _ in range(10000)]})
    baseline['pm10'] = 2*baseline.pm25
    dist = {name:{k:float(wasserstein_distance(frame[k], ref[k])) for k in ('pm25','pm10')} for name,frame in [('original_episode_base',baseline),('empirical_base',draw)]}
    forest = Forest()
    rows = []
    for seed in SEEDS:
        b = tuple(float(v) for v in random.Random(seed+81000).choice(pool))
        for scene in SCENES:
            for design, bg in [('original',None),('empirical',b)]:
                stream, _, t0 = make_scene(seed, scene, pm_background=bg)
                r = []
                update_counts(r, Counter(), scene, seed, t0, {'ml':Engine(forest,'ml')}, stream)
                rows.append(dict(design=design, reference_pm25=b[0], reference_pm10=b[1], **r[0]))
    with (out/'background_runs.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    summary={}
    for design in ('original','empirical'):
        g=[r for r in rows if r['design']==design]
        fire=[r for r in g if r['scenario'].endswith('_fire')]
        neg=[r for r in g if not r['scenario'].endswith('_fire')]
        delays=[r['fire_delay_s'] for r in fire if r['fire_delay_s'] is not None]
        summary[design]=dict(fires=len(fire),detected=len(delays),negatives=len(neg),false_positive_episodes=sum(r['fire_delay_s'] is not None or r['alerts_before_onset']>0 for r in neg),median_delay_s=statistics.median(delays) if delays else None,pre_ignition_episodes=sum(r['alerts_before_onset']>0 for r in fire))
    result=dict(source_sha256=sha,model=forest.version,seeds=list(SEEDS),development_2025=describe(dev),reference_2026=describe(ref),original_episode_base=describe(baseline),empirical_base=describe(draw),wasserstein_vs_2026=dist,detector=summary)
    (out/'background_summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path); p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(); run(a.archive,a.out)
