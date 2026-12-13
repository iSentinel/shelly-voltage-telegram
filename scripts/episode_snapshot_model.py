"""QA-only projection of finalized episodes through a supplied SQLite view."""

import json
import math
import sqlite3
from dataclasses import dataclass

ABNORMAL = frozenset(
    ("low", "warning_low", "critical_low", "warning_high", "critical_high")
)


@dataclass(frozen=True)
class EpisodeRange:
    """Immutable qualified range, independent of delivery or live state."""

    phase: str
    start: float
    end: float
    transitions: int
    abnormal_seconds: float
    count: int
    minimum: float | None
    maximum: float | None
    average: float | None


def finite_number(value):
    """Accept only finite JSON numeric values."""
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def episode_interval(raw, now, phases):
    """Reject unsupported, incomplete, future and unordered metadata."""
    if not finite_number(now) or now <= 0 or not isinstance(raw, str):
        return None
    try:
        if len(raw.encode("utf-8")) > 65536:
            return None
        event = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    if not isinstance(event, dict):
        return None
    phase = event.get("phase", "L1")
    start, end = event.get("start_at"), event.get("finalized_at")
    last = event.get("last_at")
    if not all(finite_number(v) for v in (start, end, last)):
        return None
    if not isinstance(phase, str) or phase not in phases:
        return None
    if not 0 < start <= last <= end <= now:
        return None
    rows = event.get("transitions")
    if not isinstance(rows, list) or not rows or len(rows) > 1024:
        return None
    abnormal = transition_duration(rows, start, last, end)
    if abnormal is None:
        return None
    return phase, start, end, len(rows), abnormal


def transition_duration(rows, start, last, end):
    """Validate event ordering and compute abnormal duration."""
    previous, previous_kind, total = start, None, 0.0
    allowed = ABNORMAL | {"recovered", "normal"}
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            return None
        at, kind, voltage = row.get("at"), row.get("kind"), row.get("voltage")
        if not finite_number(at) or not finite_number(voltage):
            return None
        if not isinstance(kind, str) or kind not in allowed:
            return None
        if not previous <= at <= last or not 0 <= voltage <= 400:
            return None
        if index == 0 and at != start:
            return None
        if previous_kind in ABNORMAL:
            total += at - previous
        previous, previous_kind = at, kind
    if previous_kind in ABNORMAL:
        total += end - previous
    return total


def project_episode(db: sqlite3.Connection, raw, now, phases):
    """Read only through the caller's already-open read transaction."""
    query_only = db.execute("PRAGMA query_only").fetchone()[0]
    if not db.in_transaction or query_only != 1:
        raise ValueError("read transaction required")
    interval = episode_interval(raw, now, phases)
    if interval is None:
        return None
    phase, start, end, count, abnormal = interval
    row = db.execute(
        "SELECT COUNT(*), MIN(voltage), MAX(voltage), AVG(voltage) "
        "FROM measurements WHERE phase=? AND ts>=? AND ts<=?",
        (phase, start, end),
    ).fetchone()
    return EpisodeRange(phase, start, end, count, abnormal, *row)
