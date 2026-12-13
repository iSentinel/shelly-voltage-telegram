"""Offline model of a bounded periodic status delivery mailbox.

This model has no Telegram, SQLite, worker threads or runtime integration.
Event and recovery notifications must not use its coalescing policy.
"""

from __future__ import annotations

from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class PeriodicFrame:
    """Immutable periodic payload and monotonically assigned sequence."""

    sequence: int
    payload: bytes


@dataclass(frozen=True)
class MailboxState:
    """One consistent diagnostic view, without disclosing payloads."""

    pending: int | None
    in_flight: int | None
    acknowledged: int | None
    uncertain: int | None
    coalesced: int
    closed: bool


class PeriodicMailbox:
    """Allow one in-flight frame and at most one newer periodic frame."""

    def __init__(self) -> None:
        """Initialize the non-networked scheduling state."""
        self._lock = Lock()
        self._sequence = 0
        self._pending: PeriodicFrame | None = None
        self._in_flight: PeriodicFrame | None = None
        self._acknowledged: int | None = None
        self._uncertain: int | None = None
        self._coalesced = 0
        self._closed = False

    def offer(self, payload: bytes) -> int | None:
        """Accept immutable periodic data, replacing only queued data."""
        if type(payload) is not bytes:
            raise TypeError("periodic payload must be immutable bytes")
        with self._lock:
            if self._closed or self._uncertain is not None:
                return None
            self._sequence += 1
            if self._pending is not None:
                self._coalesced += 1
            self._pending = PeriodicFrame(self._sequence, payload)
            return self._sequence

    def take(self) -> PeriodicFrame | None:
        """Claim pending work only when no delivery is outstanding."""
        with self._lock:
            if (
                self._closed
                or self._uncertain is not None
                or self._in_flight is not None
            ):
                return None
            self._in_flight, self._pending = self._pending, None
            return self._in_flight

    def complete(self, sequence: int, accepted: bool | None) -> bool:
        """Record exact completion; quarantine an ambiguous result."""
        if type(sequence) is not int or (
            accepted is not None and type(accepted) is not bool
        ):
            raise TypeError("invalid periodic completion")
        with self._lock:
            if self._in_flight is None or self._in_flight.sequence != sequence:
                return False
            if accepted is None:
                self._uncertain = sequence
                self._pending = None
            elif accepted:
                self._acknowledged = sequence
            self._in_flight = None
            return True

    def close(self) -> None:
        """Drop queued frames and retain the outstanding delivery."""
        with self._lock:
            self._closed = True
            self._pending = None

    def snapshot(self) -> MailboxState:
        """Return scheduling counters without exposing frame contents."""
        with self._lock:
            return MailboxState(
                pending=self._pending.sequence if self._pending else None,
                in_flight=(
                    self._in_flight.sequence if self._in_flight else None
                ),
                acknowledged=self._acknowledged,
                uncertain=self._uncertain,
                coalesced=self._coalesced,
                closed=self._closed,
            )
