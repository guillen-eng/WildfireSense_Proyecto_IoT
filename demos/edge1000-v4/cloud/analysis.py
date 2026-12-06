"""Non-critical calculation offloaded when the measured link is healthy.

Summaries are per zone (4x4 node blocks). The legacy network-wide format
(no zone field) is still accepted.
"""

from edge.transport import aggregate
from edge.zones import SCHEMA, FIELDS, expected_counts
from datetime import datetime
from .readings import node_name
import math
import re

ZONE = re.compile(r"z_\d{1,2}_\d{1,2}")


def _finite(x):
    return type(x) in (float, int) and math.isfinite(x)


def _span(value):
    if type(value) in (int, float) and math.isfinite(value):
        return value
    if isinstance(value, str) and 0 < len(value) <= 64:
        return value
    raise ValueError("Invalid time bound")


def summarize_zones(data):
    """Validate a whole window atomically; preserve all 64 zones, including empty."""
    if data["computed_by"] != "edge":
        raise ValueError("zone windows computed on Edge")
    expected = expected_counts(data["expected_nodes"])
    run = data["run_id"]
    start, end = data["from_ts"], data["to_ts"]
    if not isinstance(run, str) or not 1 <= len(run) <= 128:
        raise ValueError("Invalid run")
    if not _finite(start) or not _finite(end) or start > end:
        raise ValueError("Invalid bounds")
    generated = data["generated_at"]
    if not isinstance(generated, str):
        raise ValueError("Invalid generated_at")
    when = datetime.fromisoformat(generated)
    if when.tzinfo is None or when.utcoffset() is None:
        raise ValueError("Timezone required")
    zones = data["zones"]
    if not isinstance(zones, list) or len(zones) != 64:
        raise ValueError("Expected 64 zones")
    allowed = {f"z_{y}_{x}" for y in range(8) for x in range(8)}
    seen = set()
    clean = []
    ranges = ((0, 100000), (0, 100000), (-60, 100), (0, 100))
    for z in zones:
        if not isinstance(z, dict):
            raise ValueError("Invalid zone")
        key = z["zone"]
        if not isinstance(key, str) or key not in allowed or key in seen:
            raise ValueError("Invalid or duplicate zone")
        seen.add(key)
        n, reporting, planned, suspect, alarm = (z[k] for k in
            ("n", "reporting_nodes", "expected_nodes", "suspect_nodes", "alarm_nodes"))
        if any(type(v) is not int for v in (n, reporting, planned, suspect, alarm)):
            raise ValueError("Invalid counts")
        if not (planned == expected[key] and 0 <= reporting <= min(n, 16)
                and 0 <= suspect <= reporting and 0 <= alarm <= reporting
                and (n == 0) == (reporting == 0)):
            raise ValueError("Inconsistent counts")
        row = dict(zone=key, n=n, reporting_nodes=reporting,
                   expected_nodes=planned, suspect_nodes=suspect, alarm_nodes=alarm)
        for field, (lower, upper) in zip(FIELDS, ranges):
            keys = [p + field for p in ("min_", "mean_", "max_")]
            vals = [z[k] for k in keys]
            if n == 0:
                if any(v is not None for v in vals):
                    raise ValueError("Empty zone must have null statistics")
            elif not all(_finite(v) for v in vals) or not (
                lower <= vals[0] <= vals[1] + .0005
                and vals[1] <= vals[2] + .0005 and vals[2] <= upper
            ):
                raise ValueError("Invalid zone statistics")
            row.update(zip(keys, vals))
        clean.append(row)
    if not any(z["n"] for z in clean):
        raise ValueError("Empty window")
    return dict(schema=SCHEMA, computed_by="edge", run_id=run,
                from_ts=start, to_ts=end, expected_nodes=data["expected_nodes"],
                zones=sorted(clean, key=lambda z: z["zone"]),
                event_id=data["event_id"], generated_at=generated)


def summarize(data):
    if data.get("schema") == SCHEMA:
        return summarize_zones(data)
    mode = data["computed_by"]
    zone = data.get("zone")
    extra = {}
    if zone is not None:
        if not isinstance(zone, str) or not ZONE.fullmatch(zone):
            raise ValueError("Invalid zone")
        extra = dict(
            zone=zone, from_ts=_span(data["from_ts"]), to_ts=_span(data["to_ts"])
        )
    if mode == "cloud":
        samples = data["samples"]
        if not isinstance(samples, list) or not 1 <= len(samples) <= 512:
            raise ValueError("Invalid samples")
        if zone is not None:
            if not all(
                isinstance(s, dict)
                and node_name(s.get("node_id")) is not None
                and _finite(s.get("pm25"))
                for s in samples
            ):
                raise ValueError("Invalid zone samples")
            peak = max(samples, key=lambda s: s["pm25"])
            result = aggregate([s["pm25"] for s in samples])
            extra["max_node_id"] = node_name(peak["node_id"])
        else:
            if not all(_finite(x) for x in samples):
                raise ValueError("Invalid samples")
            result = aggregate(samples)
    elif mode == "edge":
        result = {k: data[k] for k in ("n", "mean_pm25", "max_pm25")}
        if (
            type(result["n"]) != int
            or not 1 <= result["n"] <= 512
            or not all(_finite(result[k]) for k in ("mean_pm25", "max_pm25"))
        ):
            raise ValueError("Invalid summary")
        if zone is not None:
            if node_name(data.get("max_node_id")) is None:
                raise ValueError("Invalid max_node_id")
            extra["max_node_id"] = node_name(data["max_node_id"])
    else:
        raise ValueError("Invalid routing mode")
    return dict(
        **result,
        **extra,
        computed_by=mode,
        generated_at=data["generated_at"],
        event_id=data["event_id"],
    )
