"""Offline exclusive-operation model; no transport or runtime authority."""

from dataclasses import dataclass
from threading import Lock

OPERATIONS = frozenset(("periodic", "event", "recovery", "command", "cleanup"))


@dataclass(frozen=True, eq=False)
class Operation:
    """An instance-local claim, not a durable delivery identifier."""

    sequence: int
    kind: str


@dataclass(frozen=True)
class OwnerState:
    """Diagnostic state without any payload or destination."""

    active: int | None
    uncertain: int | None
    closed: bool


class StatusOwner:
    """Model a single active operation across distinct publication paths."""

    def __init__(self):
        """Create an empty boot-local owner."""
        self._lock = Lock()
        self._sequence = 0
        self._active = None
        self._uncertain = None
        self._closed = False

    def claim(self, kind: str) -> Operation | None:
        """Claim only an idle, non-quarantined model."""
        if not isinstance(kind, str) or kind not in OPERATIONS:
            raise ValueError("invalid operation kind")
        with self._lock:
            if self._closed or self._uncertain is not None or self._active:
                return None
            self._sequence += 1
            self._active = Operation(self._sequence, kind)
            return self._active

    def complete(self, operation: Operation, accepted: bool | None) -> bool:
        """Require the exact active claim; unknown outcome quarantines."""
        if accepted is not None and type(accepted) is not bool:
            raise TypeError("invalid operation outcome")
        with self._lock:
            if self._active is None or self._active is not operation:
                return False
            if accepted is None:
                self._uncertain = operation.sequence
            self._active = None
            return True

    def close(self):
        """Reject future claims while preserving an outstanding operation."""
        with self._lock:
            self._closed = True

    def snapshot(self) -> OwnerState:
        """Return diagnostic state under the same lock."""
        with self._lock:
            return OwnerState(
                self._active.sequence if self._active else None,
                self._uncertain,
                self._closed,
            )
