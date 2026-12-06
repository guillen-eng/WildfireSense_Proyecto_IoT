"""RESISTO: fit paired daily T/RH background, not wildfire labels or 10 s noise."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

MD5 = '75a9b666692241e847dd084deb5bf22d'


def load(path):
    quality = Counter()
    seen, duplicate = {}, set()
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            quality['raw'] += 1
            try:
                try:
                    t = datetime.strptime(row['time'], '%Y-%m-%d %H:%M:%S.%f %z')
                except ValueError:
                    t = datetime.fromisoformat(row['time'])
                if t.tzinfo is None or t.year < 2020:
                    raise ValueError('invalid timestamp')
                site, node = row['site_id'], row['sensor_ns_id']
                if not site or not node:
                    raise ValueError('missing id')
            except (ValueError, KeyError, TypeError):
                quality['invalid_time_or_id'] += 1
                continue
            key = (site, node, t.astimezone(timezone.utc))
            if key in seen:
                duplicate.add(key)
                quality['duplicate_extra_rows'] += 1
            seen[key] = (t, row)
    bins = defaultdict(list)
    for key, (t, row) in seen.items():
        if key in duplicate:
            quality['duplicate_keys_excluded'] += 1
            continue
        try:
            temp, rh = float(row['temperature_c']), float(row['humidity_percent'])
        except (ValueError, KeyError, TypeError):
            quality['invalid_pair'] += 1
            continue
        if not (-30 <= temp <= 60 and 0 <= rh <= 100):
            quality['invalid_pair'] += 1
            continue
        if str(row.get('fire_alert_status')) != '0':
            quality['source_alert_excluded'] += 1
            continue
        if t.month not in (6, 7, 8):
            quality['outside_summer'] += 1
            continue
        quality['paired_summer_rows'] += 1
        bins[(key[0], key[1], t.date().isoformat(), t.hour)].append((temp, rh))
    site_bins = defaultdict(list)
    for (site, node, day, hour), values in bins.items():
        site_bins[(site, day, hour)].append(np.mean(values, axis=0))
    rows = [(site, day, hour, *np.median(values, axis=0))
            for (site, day, hour), values in sorted(site_bins.items())]
    quality['sensor_hours'] = len(bins)
    quality['site_hours'] = len(rows)
    return rows, dict(quality)


def design(hours):
    a = 2 * np.pi * np.asarray(hours, dtype=float) / 24
    return np.column_stack((np.ones(len(a)), np.sin(a), np.cos(a)))


def original(hours):
    s = np.sin(2 * np.pi * (np.asarray(hours) - 9) / 24)
    return np.column_stack((18 + 8*s, 70 - 25*s))


def fit(rows, seed=6812):
    days = sorted({r[1] for r in rows})
    if len(days) < 20:
        raise ValueError('Need at least 20 distinct summer dates; do not fit partial extracts')
    split = days[int(.7*len(days))]
    rng = np.random.default_rng(seed)
    result = {'split_date': split, 'development_dates': sum(d < split for d in days),
              'reference_dates': sum(d >= split for d in days), 'sites': {}, 'excluded_sites': {}}
    for site in sorted({r[0] for r in rows}):
        tr = [r for r in rows if r[0] == site and r[1] < split]
        te = [r for r in rows if r[0] == site and r[1] >= split]
        if (len({r[1] for r in tr}) < 10 or len({r[1] for r in te}) < 5
                or len({r[2] for r in tr}) < 18 or len({r[2] for r in te}) < 18):
            result['excluded_sites'][site] = {'train_hours':len(tr),'test_hours':len(te),'reason':'insufficient date/hour coverage'}
            continue
        h = [r[2] for r in tr]; ht = [r[2] for r in te]
        y = np.array([r[3:] for r in tr]); yt = np.array([r[3:] for r in te])
        x = design(h); xt = design(ht)
        coef = np.linalg.lstsq(x, y, rcond=None)[0]
        residuals = y - x@coef
        pred = xt@coef
        pred[:,1] = np.clip(pred[:,1],0,100)
        sample = xt@coef + residuals[rng.integers(len(residuals),size=len(te))]
        sample[:,1] = np.clip(sample[:,1],0,100)
        def stats(v):
            return {'quantiles_05_50_95':np.quantile(v,[.05,.5,.95],axis=0).tolist(),
                    'pearson':float(np.corrcoef(v.T)[0,1]) if np.all(np.std(v,axis=0)>0) else None}
        def rmse(v):
            return np.sqrt(np.mean((v-yt)**2,axis=0)).tolist()
        from scipy.stats import wasserstein_distance
        def wd(v):
            return [float(wasserstein_distance(v[:,i],yt[:,i])) for i in range(2)]
        result['sites'][site] = {'train_hours':len(tr),'test_hours':len(te),'coefficients':coef.tolist(),
             'amplitude':np.hypot(coef[1],coef[2]).tolist(), 'residual_pairs':residuals.tolist(),
             'rmse_original':rmse(original(ht)), 'rmse_harmonic':rmse(pred),
             'wasserstein_original':wd(original(ht)), 'wasserstein_empirical':wd(sample),
             'reference':stats(yt), 'empirical':stats(sample), 'original':stats(original(ht))}
    if not result['sites']:
        raise ValueError('No site with sufficient coverage in both date blocks')
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv',type=Path); p.add_argument('--out',type=Path,required=True)
    a = p.parse_args()
    with a.csv.open('rb') as f:
        digest = hashlib.file_digest(f,'md5').hexdigest()
    if digest != MD5:
        raise SystemExit('RESISTO checksum mismatch: '+digest)
    rows, quality = load(a.csv)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'quality.json').write_text(json.dumps(quality,indent=2)+'\n')
    result = fit(rows)
    result['source_md5'] = digest
    result['numpy'] = np.__version__
    (a.out/'climate_fit.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    with (a.out/'climate_summary.csv').open('w',newline='') as f:
        w = csv.writer(f); w.writerow(['site','train_hours','test_hours','T_mean','RH_mean','T_amp','RH_amp','T_rmse_v4','RH_rmse_v4','T_rmse_fit','RH_rmse_fit','T_wd_v4','RH_wd_v4','T_wd_emp','RH_wd_emp'])
        for site,s in result['sites'].items():
            w.writerow([site,s['train_hours'],s['test_hours'],*s['coefficients'][0],*s['amplitude'],*s['rmse_original'],*s['rmse_harmonic'],*s['wasserstein_original'],*s['wasserstein_empirical']])
    print(json.dumps(quality,indent=2)); print((a.out/'climate_summary.csv').read_text())


if __name__ == '__main__':
    main()
