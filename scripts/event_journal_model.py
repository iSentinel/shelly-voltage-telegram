"""Offline durable event model for disposable QA databases only."""

import re
from dataclasses import dataclass

MAX_PENDING = 32
MAX_RECORDS = 128
MAX_PAYLOAD = 4096
SCHEMA = """
CREATE TABLE qa_event_journal (
    seq INTEGER PRIMARY KEY,
    event_id TEXT NOT NULL UNIQUE,
    payload BLOB NOT NULL,
    state TEXT NOT NULL
        CHECK(state IN ('queued','claimed','uncertain','done')),
    attempt INTEGER NOT NULL DEFAULT 0 CHECK(attempt >= 0)
);
CREATE UNIQUE INDEX qa_one_unsettled ON qa_event_journal((1))
WHERE state IN ('claimed','uncertain');
"""


@dataclass(frozen=True)
class JournalClaim:
    """Persisted fixture identity and attempt, not a delivery receipt."""

    event_id: str
    attempt: int
    payload: bytes


def require_transaction(db):
    """The caller owns the explicit transaction and its commit."""
    if not db.in_transaction:
        raise ValueError("explicit transaction required")


def offer_event(db, event_id, payload):
    """Retain completed IDs for deduplication; report overflow explicitly."""
    require_transaction(db)
    if not isinstance(event_id, str) or not re.fullmatch(
        "[0-9a-f]{32}", event_id
    ):
        raise ValueError("invalid event ID")
    if type(payload) is not bytes or not 0 < len(payload) <= MAX_PAYLOAD:
        raise ValueError("invalid payload")
    old = db.execute(
        "SELECT payload FROM qa_event_journal WHERE event_id=?", (event_id,)
    ).fetchone()
    if old is not None:
        if old[0] != payload:
            raise ValueError("conflicting event replay")
        return True
    total, pending = db.execute(
        "SELECT count(*), count(CASE WHEN state!='done' THEN 1 END) "
        "FROM qa_event_journal"
    ).fetchone()
    if total >= MAX_RECORDS or pending >= MAX_PENDING:
        return False
    db.execute(
        "INSERT INTO qa_event_journal(event_id,payload,state) "
        "VALUES(?,?,'queued')",
        (event_id, payload),
    )
    return True


def claim_event(db):
    """Claim the oldest queued item only with no unresolved attempt."""
    require_transaction(db)
    if db.execute(
        "SELECT 1 FROM qa_event_journal WHERE state IN ('claimed','uncertain')"
    ).fetchone():
        return None
    row = db.execute(
        "SELECT event_id,attempt,payload FROM qa_event_journal "
        "WHERE state='queued' ORDER BY seq LIMIT 1"
    ).fetchone()
    if row is None:
        return None
    event_id, attempt, payload = row
    changed = db.execute(
        "UPDATE qa_event_journal SET state='claimed',attempt=attempt+1 "
        "WHERE event_id=? AND attempt=? AND state='queued'",
        (event_id, attempt),
    ).rowcount
    if changed != 1:
        raise RuntimeError("claim invariant violated")
    return JournalClaim(event_id, attempt + 1, payload)


def settle_event(db, claim, accepted):
    """Exact persisted attempt; no automatic reconciliation or replay."""
    require_transaction(db)
    if not isinstance(claim, JournalClaim) or (
        accepted is not None and type(accepted) is not bool
    ):
        raise ValueError("invalid settlement")
    state = {True: "done", False: "queued", None: "uncertain"}[accepted]
    return (
        db.execute(
            "UPDATE qa_event_journal SET state=? "
            "WHERE event_id=? AND attempt=? AND payload=? AND state='claimed'",
            (state, claim.event_id, claim.attempt, claim.payload),
        ).rowcount
        == 1
    )


def quarantine_interrupted(db):
    """At fixture restart only, preserve unresolved attempts as uncertain."""
    require_transaction(db)
    return db.execute(
        "UPDATE qa_event_journal SET state='uncertain' WHERE state='claimed'"
    ).rowcount
