"""Train from an explicit offline SQLite snapshot. Never writes live Cloud/Edge data."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from cloud.app import AlertStore
from cloud.retrain import Retrainer
from edge.model import Forest


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def snapshot(source, target):
    """SQLite backup includes committed WAL data, unlike copying the main file."""
    source, target = Path(source).resolve(), Path(target)
    if not source.is_file() or source == target.resolve() or target.exists():
        raise ValueError("Require existing source and a new snapshot file")
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=10)) as src:
        with closing(sqlite3.connect(target)) as dst:
            src.backup(dst)
            if dst.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("Snapshot integrity check failed")


def run(source, baseline, out_root):
    source, baseline, out_root = Path(source), Path(baseline), Path(out_root)
    if not source.is_file() or not baseline.is_file():
        raise ValueError("Require SQLite snapshot and baseline model")
    out_root.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="retrain-", dir=out_root))
    db = out / "cloud.sqlite"
    model = out / "forest.json"
    baseline_sha = sha(baseline)
    shutil.copyfile(baseline, model)
    if sha(model) != baseline_sha:
        raise ValueError("Baseline changed during copy")
    source_sha = sha(source)
    snapshot(source, db)
    if sha(source) != source_sha:
        raise ValueError("Input snapshot changed; use a fixed offline copy")
    store = AlertStore(db)
    trainer = Retrainer(store, out / "work", model)
    version = Forest(model).version
    active = [m["version"] for m in trainer.state()["models"] if m["status"] == "active"]
    if active != [version]:
        raise ValueError("Snapshot registry and baseline disagree")
    result = trainer.run("isolated_manual")
    if sha(model) != baseline_sha:
        raise RuntimeError("Training must not promote the baseline")
    report = dict(output=str(out), snapshot_sha256=source_sha,
                  baseline_sha256=baseline_sha, baseline_version=version,
                  result=result, registry=trainer.state(),
                  deployment="none; further OOD review and explicit transfer required")
    (out / "result.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--out-root", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.db, args.baseline, args.out_root)
    print(json.dumps(result, indent=2))
    if result["result"]["result"].startswith("error"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
