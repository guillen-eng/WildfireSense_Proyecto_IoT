"""Opt-in bounded Edge timing. All durations use a local monotonic clock.

Single event-loop owner. Totals cover all recorded calls; quantiles cover only
the most recent samples. Nested stage times are inclusive, not additive.
"""
from collections import deque
from math import ceil
from pathlib import Path
import json
import os
import time
import uuid


class Stage:
    def __init__(self, limit):
        self.recent = deque(maxlen=limit)
        self.count = self.total = self.maximum = 0

    def add(self, ns):
        self.count += 1
        self.total += ns
        self.maximum = max(self.maximum, ns)
        self.recent.append(ns)

    def report(self):
        ordered = sorted(self.recent)
        def quantile(q):
            return round(ordered[ceil(q * len(ordered)) - 1] / 1e6, 6)
        return dict(count=self.count, sample_count=len(ordered),
                    total_ms=round(self.total / 1e6, 6),
                    mean_ms=round(self.total / self.count / 1e6, 6),
                    max_ms=round(self.maximum / 1e6, 6),
                    p50_ms=quantile(.50), p95_ms=quantile(.95),
                    p99_ms=quantile(.99))


class Profiler:
    # Fixed allowlist prevents unbounded growth even if message contents change.
    STAGES = frozenset((
        "callback", "json_decode", "validation", "engine",
        "state_health", "filters", "rf_predict", "rules", "decision",
        "evidence_observe", "evidence_trigger", "zone_observe",
        "journal_save", "journal_evidence", "journal_confirm", "journal_pending",
        "publish_call", "global_flush", "zone_flush", "evidence_flush",
        "sender_to_rx", "status", "report_write", "invalid_callback",
    ))

    def __init__(self, max_runs=4, sample_limit=2048):
        if not 1 <= max_runs <= 16 or not 1 <= sample_limit <= 8192:
            raise ValueError("Invalid profiler capacity")
        self.max_runs = max_runs
        self.sample_limit = sample_limit
        self.runs = {}
        self.service = {}
        self.overflow_calls = 0
        self.report_errors = 0
        self.session = uuid.uuid4().hex
        self.start = time.monotonic()

    def add(self, run, stage, ns):
        if stage not in self.STAGES or ns < 0:
            raise ValueError("Invalid profile measurement")
        if run is None:
            bucket = self.service
        else:
            if not isinstance(run, str) or not 0 < len(run) <= 128:
                self.overflow_calls += 1
                return
            if run not in self.runs:
                if len(self.runs) >= self.max_runs:
                    self.overflow_calls += 1
                    return
                self.runs[run] = {}
            bucket = self.runs[run]
        if stage not in bucket:
            bucket[stage] = Stage(self.sample_limit)
        bucket[stage].add(ns)

    def elapsed(self, run, stage, start):
        self.add(run, stage, time.perf_counter_ns() - start)

    def call(self, run, stage, fn, *args, **kwargs):
        start = time.perf_counter_ns()
        try:
            return fn(*args, **kwargs)
        finally:
            self.elapsed(run, stage, start)

    def snapshot(self):
        def bucket(b):
            return {k: v.report() for k, v in sorted(b.items())}
        return dict(schema="edge-profile-v1", session=self.session,
                    elapsed_s=round(time.monotonic() - self.start, 3),
                    sample_limit=self.sample_limit, max_runs=self.max_runs,
                    overflow_calls=self.overflow_calls, report_errors=self.report_errors,
                    quantile_scope="last samples per stage/run; totals all recorded calls",
                    runs={k: bucket(v) for k,v in self.runs.items()},
                    service=bucket(self.service))

    def write(self, path):
        path = Path(path)
        tmp = path.with_suffix(path.suffix + ".tmp")
        start = time.perf_counter_ns()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps(self.snapshot(), allow_nan=False, indent=2), encoding="utf-8")
            os.replace(tmp, path)
        except OSError:
            self.report_errors += 1
        finally:
            self.elapsed(None, "report_write", start)
