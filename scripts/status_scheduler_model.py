"""Offline bounded coordination of periodic and non-coalesced operations."""

from collections import deque
from dataclasses import dataclass
from threading import Lock

from scripts.periodic_delivery_model import PeriodicMailbox
from scripts.status_owner_model import OPERATIONS, Operation, StatusOwner

MAX_PAYLOAD = 4096
MAX_QUEUED = 32


@dataclass(frozen=True, eq=False)
class ScheduledOperation:
    """One exact claim and immutable payload."""

    operation: Operation
    payload: bytes
    periodic_sequence: int | None = None


class StatusScheduler:
    """Coordinate private models under one lock; never perform I/O."""

    def __init__(self):
        """Initialize bounded queues and one private operation owner."""
        self._lock = Lock()
        self._owner = StatusOwner()
        self._periodic = PeriodicMailbox()
        self._ordered = deque()
        self._active = None

    def offer(self, kind: str, payload: bytes) -> bool:
        """Explicitly refuse overflow; only periodic work may coalesce."""
        if not isinstance(kind, str) or kind not in OPERATIONS:
            raise ValueError("invalid operation kind")
        if type(payload) is not bytes or len(payload) > MAX_PAYLOAD:
            raise ValueError("invalid bounded payload")
        with self._lock:
            state = self._owner.snapshot()
            if state.closed or state.uncertain is not None:
                return False
            if kind == "periodic":
                return self._periodic.offer(payload) is not None
            if len(self._ordered) >= MAX_QUEUED:
                return False
            self._ordered.append((kind, payload))
            return True

    def take(self) -> ScheduledOperation | None:
        """Prefer ordered work without removing it before confirmation."""
        with self._lock:
            if self._ordered:
                kind, payload = self._ordered[0]
                claim = self._owner.claim(kind)
                if claim is not None:
                    self._active = ScheduledOperation(claim, payload)
                    return self._active
                return None
            if self._periodic.snapshot().pending is None:
                return None
            claim = self._owner.claim("periodic")
            if claim is None:
                return None
            frame = self._periodic.take()
            if frame is None:
                raise RuntimeError("mailbox invariant violated")
            self._active = ScheduledOperation(
                claim, frame.payload, frame.sequence
            )
            return self._active

    def complete(
        self, work: ScheduledOperation, accepted: bool | None
    ) -> bool:
        """Retain rejected ordered work; quarantine on unknown outcomes."""
        if accepted is not None and type(accepted) is not bool:
            raise TypeError("invalid operation outcome")
        with self._lock:
            if self._active is None or work is not self._active:
                return False
            if not self._owner.complete(work.operation, accepted):
                raise RuntimeError("owner invariant violated")
            if work.periodic_sequence is not None:
                if not self._periodic.complete(
                    work.periodic_sequence, accepted
                ):
                    raise RuntimeError("mailbox invariant violated")
            elif accepted is True:
                self._ordered.popleft()
            if accepted is None:
                self._periodic.close()
            self._active = None
            return True

    def close(self):
        """Stop admission and drop only queued periodic work."""
        with self._lock:
            self._owner.close()
            self._periodic.close()

    def queued_ordered(self) -> int:
        """Count retained ordered work, including an active ordered head."""
        with self._lock:
            return len(self._ordered)
