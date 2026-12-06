"""Exploratory Madrid paired-hour statistics; Python + pandas/numpy/scipy.
Run: python lab/madrid_reference.py /path/to/Dataset.zip --out resultados/madrid_reference_20261206.csv
Retrospective year split, not a blinded test. No raw data is written.
"""
import argparse
import hashlib
import io
import zipfile
from pathlib import Path
import pandas as pd
import numpy as np

def analyze(path):
    with zipfile.ZipFile(path) as z:
        raw = z.read("Dataset/201200-1-calidad-aire-horario-csv.csv")
    print("Madrid CSV SHA256", hashlib.sha256(raw).hexdigest())
    m = pd.read_csv(io.BytesIO(raw), sep=";")
    keys = ["PROVINCIA","MUNICIPIO","ESTACION","ANO","MES","DIA","hour","MAGNITUD"]
    l = pd.concat([m.loc[m.MAGNITUD.isin([9,10]), keys[:-2]+["MAGNITUD",f"H{h:02}",f"V{h:02}"]].rename(columns={f"H{h:02}":"value",f"V{h:02}":"valid"}).assign(hour=h) for h in range(1,25)],ignore_index=True)
    l["value"] = pd.to_numeric(l.value, errors="coerce")
    v = l.loc[l.valid.eq("V") & l.value.ge(0) & np.isfinite(l.value)].copy()
    v = v.loc[~v.duplicated(keys,keep=False)]
    w = v.pivot(index=keys[:-1],columns="MAGNITUD",values="value").rename(columns={9:"pm25",10:"pm10"}).reset_index().dropna(subset=["pm25","pm10"])
    rows = []
    for year in (2025,2026):
        a = w[w.ANO==year]
        b = a[(a.pm10>0)&(a.pm25<=a.pm10)]
        row = dict(year=year, paired_rows=len(a), inversions=int((a.pm25>a.pm10).sum()), pm10_zero=int((a.pm10==0).sum()), ordered_positive_pairs=len(b), pearson=a.pm25.corr(a.pm10), spearman=a.pm25.corr(a.pm10,method="spearman"))
        for col in ("pm25","pm10"):
            for name,q in (("p05",.05),("median",.5),("p95",.95)):
                row[f"{col}_{name}"] = a[col].quantile(q)
        for name,q in (("p05",.05),("median",.5),("p95",.95)):
            row[f"ratio_ordered_{name}"] = (b.pm25/b.pm10).quantile(q)
        summer = a[a.MES.isin([6,7,8])]
        for col in ("pm25","pm10"):
            for name,q in (("p05",.05),("median",.5),("p95",.95)):
                row[f"summer_{col}_{name}"] = summer[col].quantile(q)
        rows.append(row)
    return pd.DataFrame(rows)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive",type=Path)
    p.add_argument("--out",type=Path,required=True)
    a = p.parse_args()
    result = analyze(a.archive)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    result.to_csv(a.out,index=False)
    print(result.to_string(index=False))
