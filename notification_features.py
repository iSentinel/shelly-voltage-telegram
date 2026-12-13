"""Persistent voltage episode and instability helpers."""

from __future__ import annotations

import json
import math
import sqlite3
from dataclasses import dataclass

ABNORMAL_KINDS = {
    "low",
    "warning_low",
    "critical_low",
    "warning_high",
    "critical_high",
}


def load_json_object(raw: str | None) -> dict | None:
    """Load a stored JSON object or return None for invalid data."""

    if not raw:
        return None
    try:
        value = json.loads(raw)
    except (TypeError, ValueError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def transition_state(kind: str) -> str:
    """Reduce event detail to low, high, or normal for stability tracking."""

    if kind.endswith("_high"):
        return "high"
    if kind.endswith("_low") or kind == "low":
        return "low"
    return "normal"


def new_episode(kind: str, voltage: float, at: float, phase: str) -> dict:
    """Create one persistent voltage episode."""

    return {
        "start_at": at,
        "last_at": at,
        "phase": phase,
        "transitions": [{"at": at, "kind": kind, "voltage": voltage}],
        "finalized_at": None,
    }


def update_episode(
    episode: dict | None,
    kind: str,
    voltage: float,
    at: float,
    phase: str,
    window_seconds: float,
) -> dict:
    """Append a transition or start a new fixed-deadline episode."""

    if not episode or at - float(episode.get("start_at", 0)) > window_seconds:
        return new_episode(kind, voltage, at, phase)
    transitions = list(episode.get("transitions") or [])
    current = transition_state(kind)
    previous = (
        transition_state(str(transitions[-1]["kind"])) if transitions else None
    )
    if current != previous:
        transitions.append({"at": at, "kind": kind, "voltage": voltage})
    episode = dict(episode)
    episode.update(last_at=at, transitions=transitions, finalized_at=None)
    return episode


def abnormal_seconds(episode: dict, end_at: float) -> float:
    """Calculate time spent outside normal from confirmed transitions."""

    rows = list(episode.get("transitions") or [])
    total = 0.0
    for index, row in enumerate(rows):
        start = float(row["at"])
        stop = (
            end_at if index + 1 == len(rows) else float(rows[index + 1]["at"])
        )
        if str(row["kind"]) in ABNORMAL_KINDS:
            total += max(0.0, stop - start)
    return total


def load_history(raw: str | None) -> list[dict]:
    """Load a persisted compact transition history."""

    if not raw:
        return []
    try:
        value = json.loads(raw)
    except (TypeError, ValueError, json.JSONDecodeError):
        return []
    return value if isinstance(value, list) else []


def update_history(
    history: list[dict],
    kind: str,
    phase: str,
    at: float,
    keep_seconds: float = 3600,
) -> list[dict]:
    """Append a state change and keep only recent deduplicated transitions."""

    state = transition_state(kind)
    fresh = [
        row for row in history if at - float(row.get("at", 0)) <= keep_seconds
    ]
    if (
        fresh
        and fresh[-1].get("state") == state
        and fresh[-1].get("phase") == phase
    ):
        return fresh
    fresh.append({"at": at, "state": state, "phase": phase})
    return fresh[-100:]


def instability_count(
    history: list[dict], now: float, seconds: float = 900
) -> int:
    """Count confirmed state transitions inside the instability window."""

    return sum(
        1 for row in history if 0 <= now - float(row.get("at", 0)) <= seconds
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
    allowed = ABNORMAL_KINDS | {"recovered", "normal"}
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
        if previous_kind in ABNORMAL_KINDS:
            total += at - previous
        previous, previous_kind = at, kind
    if previous_kind in ABNORMAL_KINDS:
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


def stored_event_identity(raw, now, phases):
    """Validate persisted event identity without interpreting delivery."""
    if not isinstance(raw, str) or not finite_number(now) or now <= 0:
        return None
    event = load_json_object(raw)
    if event is None:
        return None
    kind = event.get("kind")
    phase = event.get("phase", "L1")
    voltage = event.get("voltage")
    frequency = event.get("frequency")
    stamp = event.get("timestamp")
    if not isinstance(kind, str) or kind not in ABNORMAL_KINDS | {"recovered"}:
        return None
    if not isinstance(phase, str) or phase not in phases:
        return None
    if not all(finite_number(v) for v in (voltage, frequency, stamp)):
        return None
    if not 0 <= voltage <= 400 or not 0 <= frequency <= 100:
        return None
    if not 0 < stamp <= now:
        return None
    return kind, voltage, frequency, stamp, phase


def event_context_matches(raw, live, now, phases):
    """Compare observed identities, not a synchronization guarantee."""
    if raw is None:
        return live is None
    identity = stored_event_identity(raw, now, phases)
    return identity is not None and identity == live
