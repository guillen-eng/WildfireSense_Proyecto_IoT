#!/usr/bin/env python3
"""Recalcula los resumenes P4/P5 y P6/P7 desde los CSV por evaluacion y los compara
con summary.json (fuente del proyecto). Uso: python -I scripts/reproducir_p4p5_p6p7.py"""
import csv, json, statistics as st
from pathlib import Path
D = Path(__file__).resolve().parents[1]
FIRE = ('slow_fire', 'fast_fire')
def num(x):
    return None if x in ('', 'None') else float(x)
def rows(p):
    return list(csv.DictReader((D / p).open(encoding='utf-8')))
def clean(e):
    return num(e['delay_s']) is not None and int(e['pre_alerts']) == 0
def summarize(x):
    fire = [e for e in x if e['scene'] in FIRE]
    neg = [e for e in x if e['scene'] not in FIRE]
    det = [num(e['delay_s']) for e in fire if clean(e)]
    fp = sum(1 for e in neg if int(e['pre_alerts']) + int(e['post_alerts']) > 0)
    return dict(clean_detected=len(det), fire=len(fire), fp=fp, neg=len(neg),
                mean=round(st.mean(det), 2) if det else None)
ok = True
ep = rows('p4_p5/episodes.csv')
assert len(ep) == 1260, len(ep)
print('P4/P5 filas:', len(ep))
for m, gt, per in [('rf', 'v4', '10'), ('rules', 'v4', '10'), ('rf', 'historic', '10'), ('rules', 'historic', '10')]:
    r = summarize([e for e in ep if e['method'] == m and e['gate'] == gt and e['period_s'] == per])
    print(f'  {m:5s} {gt:8s} T={per}s ->', r)
f = rows('p6_p7/faults.csv'); g = rows('p6_p7/geometry.csv'); s = json.load(open(D / 'p6_p7/summary.json'))
assert len(f) == 504 and len(g) == 84
print('P7 corrupcion (FP en 48 episodios negativos, deteccion limpia en 24 de fuego):')
for mode in dict.fromkeys(e['mode'] for e in f):
    r = summarize([e for e in f if e['mode'] == mode]); print(f'  {mode:11s}', r)
    ref = s['faults'][mode]
    ok &= r['fp'] == ref['false_positive_episodes'] and r['clean_detected'] == ref['clean_detected']
print('P6 geometria:')
for layout in dict.fromkeys(e['layout'] for e in g):
    r = summarize([e for e in g if e['layout'] == layout]); print(f'  {layout:14s}', r)
    ref = s['geometry'][layout]
    ok &= r['fp'] == ref['false_positive_episodes'] and r['clean_detected'] == ref['clean_detected']
print('COINCIDE CON summary.json' if ok else 'DISCREPANCIA')
raise SystemExit(0 if ok else 1)
