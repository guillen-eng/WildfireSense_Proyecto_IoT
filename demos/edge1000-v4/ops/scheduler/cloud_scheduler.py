#!/usr/bin/env python3
"""Experimental host-side scheduler for the isolated WildfireSense trainer (Linux).

One invocation = one check. No deployment, no model promotion, no direct writes
into the receiver database. Requires an explicit receiver or an offline snapshot.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
import sqlite3
import subprocess
import time
import uuid

BASELINE_SHA = "31fc35607f7dd8b147b6cb0bdcbd86e24484c8b8046f015c71fba614757c4a7b"
GOOD = {"candidate", "rejected"}


def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def atomic_json(path, data):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, sort_keys=True, indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    dfd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)


def read_state(path):
    return json.loads(path.read_text()) if path.exists() else {}


def snapshot_copy(source, dest):
    source, dest = Path(source).resolve(), Path(dest).resolve()
    if not source.is_file() or source == dest or dest.exists():
        raise ValueError("snapshot source must exist and destination must be new")
    with contextlib.closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True, timeout=10)) as src:
        with contextlib.closing(sqlite3.connect(dest)) as dst:
            src.backup(dst)
            if dst.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("SQLite integrity check failed")


def effective_labels(path):
    """Same manual-over-scenario precedence as cloud.labels.effective.

    Timestamp excluded: rewriting an identical label is not a semantic change.
    Counts here are labels, not eligible exported training rows.
    """
    with contextlib.closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        rows = conn.execute("SELECT incident_id,label,true_class,source FROM labels "
                            "ORDER BY CASE source WHEN 'scenario' THEN 0 ELSE 1 END, incident_id")
        return {incident: [label, klass, source] for incident, label, klass, source in rows}


def fingerprint(labels):
    return hashlib.sha256(json.dumps(labels, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def decision(state, labels, timestamp, min_new=10, cooldown=21600, max_attempts=3, *, min_classes=2):
    processed = state.get("processed_labels", {})
    new = sum(processed.get(k) != v for k, v in labels.items())
    removed = sorted(set(processed) - set(labels))
    fp = fingerprint(labels)
    out = dict(fingerprint=fp, new_or_modified=new, removed=removed, effective_labels=len(labels),
               classes=sorted({v[1] for v in labels.values()}))
    # Deletion of a previously processed label is a data-governance issue; do not silently consume it.
    if removed:
        return dict(out, action="needs_review_removed_labels")
    if not new:
        return dict(out, action="skipped_no_new")
    if new < min_new or len(out["classes"]) < min_classes:
        return dict(out, action="skipped_insufficient")
    if timestamp < state.get("last_success_at", 0) + cooldown and "last_success_at" in state:
        return dict(out, action="skipped_cooldown")
    failures = state.get("failures", 0) if state.get("failure_fingerprint") == fp else 0
    if failures >= max_attempts:
        return dict(out, action="needs_attention")
    if state.get("failure_fingerprint") == fp and timestamp < state.get("retry_after", 0):
        return dict(out, action="skipped_backoff")
    return dict(out, action="train")


def transition(state, labels, status, timestamp, retry_base=900):
    """Commit semantic marker only after a completed candidate/rejected gate."""
    state = dict(state)
    state.pop("active_job", None)
    state["last_status"] = status
    fp = fingerprint(labels)
    if status in GOOD:
        state.update(processed_labels=labels, last_success_at=timestamp, failures=0,
                     failure_fingerprint=None, retry_after=0)
    else:
        count = state.get("failures", 0) + 1 if state.get("failure_fingerprint") == fp else 1
        state.update(failures=count, failure_fingerprint=fp,
                     retry_after=timestamp + min(retry_base * 2 ** (count - 1), 21600))
    return state


def command(args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def assert_disposable_receiver(receiver):
    info = json.loads(command(["docker", "inspect", receiver], capture_output=True, timeout=30).stdout)[0]
    labels = info["Config"].get("Labels") or {}
    if labels.get("com.docker.compose.project") != "wf-repro-cloud" or labels.get("com.docker.compose.service") != "cloud":
        raise ValueError("receiver is not the independent wf-repro-cloud service")
    mounts = [m for m in info.get("Mounts", []) if m.get("Destination") == "/app/state"]
    if len(mounts) != 1 or mounts[0].get("Type") != "volume" or not mounts[0].get("Name", "").startswith("wf-repro-"):
        raise ValueError("receiver does not have a dedicated reproduction volume")
    if not info["State"]["Running"]:
        raise ValueError("receiver not running")
    command(["docker", "exec", receiver, "python", "-c",
             "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/health',timeout=5).read()"],
            timeout=15, capture_output=True)


def capture_receiver(receiver, target):
    assert_disposable_receiver(receiver)
    # A unique temporary file in the explicitly selected receiver; never copy live SQLite raw.
    remote = "/tmp/wf-sched-" + uuid.uuid4().hex + ".sqlite"
    code = "import sys; from lab.isolated_retrain import snapshot; snapshot('/app/state/cloud.sqlite', sys.argv[1])"
    try:
        command(["docker", "exec", receiver, "python", "-c", code, remote], timeout=120)
        command(["docker", "cp", receiver + ":" + remote, str(target)], timeout=120)
    finally:
        subprocess.run(["docker", "exec", receiver, "rm", "-f", remote], timeout=30, check=False)


def trainer_command(image, baseline, snapshot, output, job):
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise ValueError("Pin the locally built trainer by its full image ID")
    return ["docker", "run", "--rm", "--pull", "never", "--name", job,
            "--network", "none", "--cpus", "1", "--memory", "3g",
            "--memory-swap", "3g",
            "--mount", f"type=bind,source={snapshot},target=/input/cloud.sqlite,readonly",
            "--mount", f"type=bind,source={baseline},target=/app/models/forest.json,readonly",
            "--mount", f"type=bind,source={output},target=/exchange",
            image, "python", "-m", "lab.isolated_retrain", "--db", "/input/cloud.sqlite",
            "--baseline", "/app/models/forest.json", "--out-root", "/exchange"]


def run_trainer(repo, baseline, snapshot, output, job, image, timeout):
    args = trainer_command(image, baseline, snapshot, output, job)
    try:
        with (output / "trainer.log").open("w") as log:
            command(args, cwd=repo, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
    except subprocess.TimeoutExpired:
        # Only the unique disposable trainer; never a service or volume.
        subprocess.run(["docker", "rm", "-f", job], timeout=60, check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        raise
    reports = list(output.glob("retrain-*/result.json"))
    if len(reports) != 1:
        raise RuntimeError("Expected exactly one isolated trainer receipt")
    return json.loads(reports[0].read_text())


def validate_demo_policy(demo, snapshot, min_classes):
    if demo and snapshot is None:
        raise ValueError("demo mode requires an offline snapshot")
    if min_classes not in (1, 2):
        raise ValueError("min_classes must be 1 or 2")
    if min_classes == 1 and (not demo or snapshot is None):
        raise ValueError("single-class override requires --demo and --snapshot (offline only)")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", required=True, type=Path, help="demos/edge1000-v4 in independent clone")
    p.add_argument("--baseline", required=True, type=Path, help="copy of frozen forest.json")
    p.add_argument("--state-dir", required=True, type=Path)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--snapshot", type=Path, help="offline SQLite source")
    src.add_argument("--receiver", help="explicit disposable Cloud container name")
    p.add_argument("--execute", action="store_true", help="allow an isolated trainer job; otherwise only check")
    p.add_argument("--trainer-image", help="full local SHA-256 image ID; required with --execute")
    p.add_argument("--min-new", type=int, default=10)
    p.add_argument("--min-classes", type=int, choices=(1, 2), default=2,
                   help="1 only for explicitly declared offline demo; normal policy remains 2")
    p.add_argument("--cooldown", type=int, default=21600)
    p.add_argument("--timeout", type=int, default=7200)
    p.add_argument("--min-free-gib", type=float, default=5)
    p.add_argument("--demo", action="store_true", help="allow reduced thresholds for a labelled fixture")
    a = p.parse_args()
    try:
        validate_demo_policy(a.demo, a.snapshot, a.min_classes)
    except ValueError as exc:
        p.error(str(exc))
    if a.execute and not re.fullmatch(r"sha256:[0-9a-f]{64}", a.trainer_image or ""):
        p.error("--execute requires --trainer-image with a full local image ID")
    if min(a.min_new, a.timeout) < 1 or a.cooldown < 0 or a.min_free_gib < 1:
        p.error("invalid policy values")
    if not a.demo and (a.min_new < 10 or a.cooldown < 21600):
        p.error("reduced training thresholds require --demo")
    # Receiver mode additionally verifies Compose project and independent volume before snapshot.
    if a.execute or a.receiver:
        if os.environ.get("DOCKER_HOST"):
            p.error("DOCKER_HOST override forbidden")
        ctx = command(["docker", "context", "show"], capture_output=True, timeout=30).stdout.strip()
        endpoint = json.loads(command(["docker", "context", "inspect", ctx], capture_output=True, timeout=30).stdout)[0]
        if not endpoint["Endpoints"]["docker"]["Host"].startswith("unix://"):
            p.error("local Linux Docker socket required")
    repo, baseline, state_dir = a.repo.resolve(), a.baseline.resolve(), a.state_dir.resolve()
    if not (repo / "docker-compose.two-pc-cloud.yml").is_file() or baseline.name != "forest.json":
        p.error("invalid repository or baseline path")
    if baseline == (repo / "models/forest.json").resolve():
        p.error("use a separate copy of the baseline")
    if digest(baseline) != BASELINE_SHA:
        p.error("baseline hash does not match the frozen model")
    if state_dir == repo.parents[1] or repo.parents[1] in state_dir.parents:
        p.error("scheduler state must be outside the repository")
    state_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    st = state_dir / "state.json"
    import shutil
    with (state_dir / "scheduler.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("skipped_locked")
            return 0
        state = read_state(st)
        # Crash-safe refusal: require explicit inspection of an interrupted job, no concurrent retry.
        if state.get("active_job"):
            print(json.dumps({"action": "needs_attention_interrupted_job", "job": state["active_job"]}))
            return 2
        if shutil.disk_usage(state_dir).free < a.min_free_gib * 1024**3:
            print("skipped_disk_space")
            return 0
        run_id = uuid.uuid4().hex
        run_dir = state_dir / ("cycle-" + run_id)
        run_dir.mkdir(mode=0o700)
        snap = run_dir / "input.sqlite"
        source_sha = None
        if a.snapshot:
            source_sha = digest(a.snapshot)
            snapshot_copy(a.snapshot, snap)
            if digest(a.snapshot) != source_sha:
                raise RuntimeError("offline source changed during snapshot")
        else:
            capture_receiver(a.receiver, snap)
        labels = effective_labels(snap)
        timestamp = time.time()
        plan = decision(state, labels, timestamp, a.min_new, a.cooldown, min_classes=a.min_classes)
        receipt = dict(plan, cycle=run_id, at=now_iso(), demo=a.demo,
                       baseline_sha256=BASELINE_SHA, snapshot_sha256=digest(snap), execute=a.execute,
                       source_snapshot_sha256=source_sha, trainer_image=a.trainer_image,
                       policy=dict(min_new=a.min_new, min_classes=a.min_classes, cooldown_s=a.cooldown))
        if plan["action"] != "train" or not a.execute:
            atomic_json(run_dir / "receipt.json", receipt)
            # Skip snapshots can be large; retain receipt and hash, not a second DB copy.
            snap.unlink()
            print(json.dumps(receipt, indent=2))
            return 0
        job = "wf-sched-" + run_id
        state["active_job"] = {"name": job, "cycle": run_id, "at": now_iso()}
        atomic_json(st, state)
        output = run_dir / "trainer-output"
        output.mkdir()
        status = "error"
        try:
            report = run_trainer(repo, baseline, snap, output, job, a.trainer_image, a.timeout)
            if report["baseline_sha256"] != BASELINE_SHA or report["snapshot_sha256"] != receipt["snapshot_sha256"]:
                raise RuntimeError("trainer receipt hash mismatch")
            status = report["result"]["result"]
            receipt["trainer_result"] = report["result"]
        except subprocess.TimeoutExpired:
            status = "timeout"
        except Exception as exc:
            receipt["error"] = type(exc).__name__ + ": " + str(exc)
        if digest(baseline) != BASELINE_SHA:
            # Keep active marker, require investigation; no advancement.
            receipt.update(status="baseline_changed", promotion=False)
            atomic_json(run_dir / "receipt.json", receipt)
            raise RuntimeError("baseline changed; stop and investigate")
        # If Docker cleanup or daemon health is uncertain, keep active marker and refuse future runs.
        try:
            names = command(["docker", "ps", "-a", "--format", "{{.Names}}"], capture_output=True, timeout=30).stdout.splitlines()
            if job in names:
                raise RuntimeError("trainer container still exists")
        except Exception as exc:
            receipt.update(status="needs_attention_job_cleanup", error=str(exc), promotion=False)
            atomic_json(run_dir / "receipt.json", receipt)
            return 2
        receipt.update(status=status, promotion=False)
        atomic_json(run_dir / "receipt.json", receipt)
        atomic_json(st, transition(state, labels, status, time.time()))
        print(json.dumps(receipt, indent=2))
        return 0 if status in GOOD or status == "no_data" else 1


if __name__ == "__main__":
    raise SystemExit(main())
