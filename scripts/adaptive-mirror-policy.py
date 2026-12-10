"""Compatibility loader for the shared adaptive scheduling policy."""

from pathlib import Path
from runpy import run_path

_POLICY = run_path(
    str(Path(__file__).resolve().parents[1] / "adaptive_status.py")
)
for _name in (
    "PHASES",
    "FAST",
    "MEDIUM",
    "STABLE",
    "empty",
    "finite",
    "validate_snapshot",
    "validate_state",
    "interval",
    "decide",
    "confirmed",
    "failed",
    "card_sample",
):
    globals()[_name] = _POLICY[_name]
