"""Atomic event/detector capture in a disposable QA schema."""

import json

from scripts.event_journal_model import (
    MAX_PAYLOAD,
    offer_event,
    require_transaction,
)

CAPTURE_SCHEMA = """
CREATE TABLE qa_detector (
    phase TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    detector BLOB NOT NULL
);
"""


def capture_event(db, event_id, phase, event, detector):
    """Couple queue admission and detector state in one transaction.

    Identical replay must never rewind the detector. The caller owns
    BEGIN IMMEDIATE and the outer commit. No transport is performed.
    """
    require_transaction(db)
    if phase not in ("L1", "L2", "L3"):
        raise ValueError("invalid phase")
    if type(event) is not bytes or type(detector) is not bytes:
        raise ValueError("immutable capture required")
    if len(event) + len(detector) > MAX_PAYLOAD // 2:
        raise ValueError("capture exceeds payload budget")
    payload = json.dumps(
        [phase, event.hex(), detector.hex()], separators=(",", ":")
    ).encode("ascii")
    db.execute("SAVEPOINT qa_capture")
    try:
        old = db.execute(
            "SELECT 1 FROM qa_event_journal WHERE event_id=?", (event_id,)
        ).fetchone()
        accepted = offer_event(db, event_id, payload)
        if accepted and old is None:
            db.execute(
                "INSERT INTO qa_detector(phase,event_id,detector) "
                "VALUES(?,?,?) ON CONFLICT(phase) DO UPDATE SET "
                "event_id=excluded.event_id,detector=excluded.detector",
                (phase, event_id, detector),
            )
        db.execute("RELEASE qa_capture")
    except BaseException:
        db.execute("ROLLBACK TO qa_capture")
        db.execute("RELEASE qa_capture")
        raise
    return accepted
