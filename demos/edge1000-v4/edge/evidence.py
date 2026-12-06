"""Bounded incident evidence in event time, independent of the detector."""
from collections import OrderedDict, Counter, deque
from dataclasses import dataclass, field
import uuid

EVIDENCE = "wildfiresense/edge/evidence"
FIELDS = ("PM2.5", "PM10", "temperature", "humidity")
TRIGGERS = frozenset(("suspected_fire", "unconfirmed_fire_risk", "sos_alert"))
WINDOW_MS = 600_000


@dataclass
class Capture:
    start: int
    until: int
    pending: list = field(default_factory=list)


class EvidenceBuffer:
    def __init__(self, emit, *, max_nodes=4096, history_rows=64, max_active=128,
                 batch_rows=32):
        if not (max_nodes > 0 and 1 <= history_rows <= 64 and max_active > 0
                and 1 <= batch_rows <= 64):
            raise ValueError("Invalid evidence limits")
        self.emit = emit
        self.max_nodes = max_nodes
        self.history_rows = history_rows
        self.max_active = max_active
        self.batch_rows = batch_rows
        self.history = OrderedDict()
        self.active = OrderedDict()
        self.count = Counter()

    def _emit(self, key, rows):
        if not rows:
            return
        run, node = key
        ident = uuid.uuid4().hex
        batch = dict(event_id=ident, batch_id=ident, run_id=run, readings=[
            dict(id=node, ts=t, boot_id=boot, seq=seq, kind="periodic",
                 values=dict(zip(FIELDS, values))) for t, boot, seq, values in rows
        ])
        self.emit(batch)

    def _flush(self, key, capture):
        self._emit(key, capture.pending)
        capture.pending.clear()

    def observe(self, run, node, boot, seq, t, values):
        """Only call for telemetry already accepted by Engine, not SOS or rejects."""
        ts = round(t * 1000)
        # Match the existing Cloud parser / SQLite integer domain.
        if not (0 < ts < 2**63 and 0 <= seq < 2**63 and 0 < len(boot) <= 64):
            self.count["evidence_incompatible_readings"] += 1
            return
        key = (run, node)
        row = (ts, boot, seq, values)
        if key not in self.history:
            if len(self.history) >= self.max_nodes:
                self.history.popitem(last=False)
                self.count["evidence_history_evictions"] += 1
            self.history[key] = deque(maxlen=self.history_rows)
        buf = self.history[key]
        while buf and buf[0][0] < ts - WINDOW_MS:
            buf.popleft()
        if len(buf) == self.history_rows:
            self.count["evidence_history_overwrites"] += 1
        buf.append(row)
        self.history.move_to_end(key)
        cap = self.active.get(key)
        if cap is not None:
            if ts > cap.until:
                self._flush(key, cap)
                del self.active[key]
            elif ts >= cap.start - WINDOW_MS:
                cap.pending.append(row)
                if len(cap.pending) >= self.batch_rows:
                    self._flush(key, cap)

    def trigger(self, run, node, t, neighbour=None):
        ts = round(t * 1000)
        for n in dict.fromkeys((node, neighbour)):
            if n is None:
                continue
            key = (run, n)
            cap = self.active.get(key)
            if cap is not None and ts <= cap.until:
                cap.until = max(cap.until, ts + WINDOW_MS)
                self.active.move_to_end(key)
                continue
            if cap is not None:
                self._flush(key, cap)
                del self.active[key]
            if len(self.active) >= self.max_active:
                old, dropped = self.active.popitem(last=False)
                self._flush(old, dropped)
                self.count["evidence_capture_evictions"] += 1
            self.active[key] = Capture(ts, ts + WINDOW_MS)
            self._emit(key, [r for r in self.history.get(key, ())
                             if ts - WINDOW_MS <= r[0] <= ts])

    def flush(self):
        for key, cap in self.active.items():
            self._flush(key, cap)
