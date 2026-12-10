"""Adaptive, edit-only status scheduling shared by native and mirror paths."""

import math

PHASES = ("L1", "L2", "L3")
FAST = 10
MEDIUM = 15
STABLE = 60


def empty():
    """Start without claiming a previously confirmed delivery."""
    return dict(last=None, phases=None, blocked_until=0.0)


def finite(value):
    """Accept only finite numeric observations, never booleans."""
    return type(value) in (float, int) and math.isfinite(value)


def validate_snapshot(snapshot):
    """Require all phases and suppress voltage for non-online states."""
    if not isinstance(snapshot, dict) or set(snapshot) != set(PHASES):
        raise ValueError("invalid phase inventory")
    for value in snapshot.values():
        if not isinstance(value, list) or len(value) != 3:
            raise ValueError("invalid phase observation")
        status, quality, voltage = value
        if not isinstance(status, str) or not isinstance(quality, str):
            raise ValueError("invalid phase state")
        if not status or not quality or max(len(status), len(quality)) > 32:
            raise ValueError("invalid phase state length")
        if status == "online":
            if not finite(voltage) or not 0 <= voltage < 500:
                raise ValueError("invalid online voltage")
        elif voltage is not None:
            raise ValueError("non-online voltage")


def validate_state(state, now):
    """Validate bounded state and reject a regressed monotonic clock."""
    if not finite(now) or now < 0:
        raise ValueError("invalid clock")
    if not isinstance(state, dict) or set(state) != set(empty()):
        raise ValueError("invalid schedule state")
    last = state["last"]
    blocked = state["blocked_until"]
    if not finite(blocked) or blocked < 0:
        raise ValueError("invalid backoff")
    if last is None:
        if state["phases"] is not None:
            raise ValueError("unconfirmed phase state")
    else:
        if not finite(last) or not 0 <= last <= now:
            raise ValueError("clock regression")
        validate_snapshot(state["phases"])


def interval(previous, current):
    """Classify changes against last confirmed, not last polled, data."""
    validate_snapshot(previous)
    validate_snapshot(current)
    delta = 0.0
    for phase in PHASES:
        old, new = previous[phase], current[phase]
        if old[:2] != new[:2]:
            return FAST, "phase-or-quality"
        if new[2] is not None:
            delta = max(delta, abs(new[2] - old[2]))
    if delta >= 5:
        return FAST, "voltage-fast"
    if delta >= 2:
        return MEDIUM, "voltage-medium"
    return STABLE, "stable"


def decide(state, current, now):
    """Return whether an edit is due, respecting Telegram cooldown."""
    validate_state(state, now)
    validate_snapshot(current)
    if now < state["blocked_until"]:
        return False, "cooldown"
    if state["last"] is None:
        return True, "initial"
    delay, reason = interval(state["phases"], current)
    return now - state["last"] >= delay, reason


def confirmed(current, now):
    """Advance the comparison baseline only after confirmed delivery."""
    validate_snapshot(current)
    if not finite(now) or now < 0:
        raise ValueError("invalid clock")
    return dict(last=now, phases=current, blocked_until=0.0)


def failed(state, now, retry_after=None):
    """Keep the previous baseline and respect the full server delay."""
    validate_state(state, now)
    delay = 30
    if retry_after is not None:
        delay = max(60, retry_after) if finite(retry_after) else 60
    return dict(state, blocked_until=max(state["blocked_until"], now + delay))


def card_sample(measurements):
    """Use the renderer's exact phase status, severity and visible voltage."""
    sample = {
        phase: [
            value["status"],
            value.get("quality", "unknown"),
            value.get("voltage") if value["status"] == "online" else None,
        ]
        for phase, value in measurements.items()
    }
    validate_snapshot(sample)
    return sample
