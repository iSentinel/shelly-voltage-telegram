"""Disposable SQLite durability and restart tests, without transport."""

import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from unittest import TestCase

from scripts.event_journal_model import (
    MAX_PENDING,
    MAX_RECORDS,
    SCHEMA,
    claim_event,
    offer_event,
    quarantine_interrupted,
    settle_event,
)


def event_id(n):
    """Build a deterministic fixture identity."""
    return f"{n:032x}"


class EventJournalModelTests(TestCase):
    """Verify persisted state, not actual delivery."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "qa.sqlite"
        self.db = self.connect()
        self.addCleanup(self.db.close)
        self.db.executescript(SCHEMA)

    def connect(self):
        """Open only the test-owned database."""
        db = sqlite3.connect(self.path)
        db.execute("PRAGMA synchronous=FULL")
        return db

    def begin(self):
        """Begin a serialized fixture write transaction."""
        self.db.execute("BEGIN IMMEDIATE")

    def test_fifo_rejection_and_stale_attempt(self):
        self.begin()
        offer_event(self.db, event_id(1), b"one")
        offer_event(self.db, event_id(2), b"two")
        first = claim_event(self.db)
        self.assertIsNone(claim_event(self.db))
        self.assertTrue(settle_event(self.db, first, False))
        second = claim_event(self.db)
        self.assertEqual(second.attempt, 2)
        self.assertEqual(second.event_id, first.event_id)
        self.assertFalse(settle_event(self.db, first, True))
        self.assertTrue(settle_event(self.db, second, True))
        self.assertEqual(claim_event(self.db).event_id, event_id(2))
        self.db.commit()

    def test_restart_retains_queued_and_quarantines_claim(self):
        self.begin()
        offer_event(self.db, event_id(1), b"one")
        offer_event(self.db, event_id(2), b"two")
        claim = claim_event(self.db)
        self.db.commit()
        self.db.close()
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.assertIsNone(claim_event(db))
            self.assertEqual(quarantine_interrupted(db), 1)
            self.assertFalse(settle_event(db, claim, True))
            self.assertIsNone(claim_event(db))
            states = db.execute(
                "SELECT state FROM qa_event_journal ORDER BY seq"
            ).fetchall()
            self.assertEqual(states, [("uncertain",), ("queued",)])

    def test_committed_identity_replay_and_conflict(self):
        self.begin()
        self.assertTrue(offer_event(self.db, event_id(1), b"one"))
        self.assertTrue(settle_event(self.db, claim_event(self.db), True))
        self.db.commit()
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.assertTrue(offer_event(db, event_id(1), b"one"))
            with self.assertRaisesRegex(ValueError, "conflicting"):
                offer_event(db, event_id(1), b"other")
            self.assertIsNone(claim_event(db))

    def test_uncommitted_changes_rollback(self):
        self.begin()
        offer_event(self.db, event_id(1), b"one")
        self.db.rollback()
        self.begin()
        self.assertIsNone(claim_event(self.db))
        self.db.rollback()

    def test_bounds_and_unknown_outcome(self):
        self.begin()
        for n in range(MAX_PENDING):
            self.assertTrue(offer_event(self.db, event_id(n), b"x"))
        self.assertFalse(offer_event(self.db, event_id(999), b"x"))
        self.assertTrue(settle_event(self.db, claim_event(self.db), None))
        self.assertIsNone(claim_event(self.db))
        self.assertFalse(offer_event(self.db, event_id(999), b"x"))
        self.db.commit()

    def test_tombstone_bound_and_transaction_requirement(self):
        with self.assertRaises(ValueError):
            offer_event(self.db, event_id(1), b"x")
        self.begin()
        for n in range(MAX_RECORDS):
            self.assertTrue(offer_event(self.db, event_id(n), b"x"))
            self.assertTrue(settle_event(self.db, claim_event(self.db), True))
        self.assertFalse(offer_event(self.db, event_id(999), b"x"))
        self.assertTrue(offer_event(self.db, event_id(1), b"x"))
        self.db.commit()
