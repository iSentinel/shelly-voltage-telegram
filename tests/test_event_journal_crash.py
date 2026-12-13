"""Process-exit qualification of disposable SQLite delivery state."""

import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from unittest import TestCase

from scripts.event_journal_model import (
    SCHEMA,
    claim_event,
    offer_event,
    quarantine_interrupted,
)

FIRST = "1" * 32
SECOND = "2" * 32
CHILD = """
import os
import sqlite3
import sys

from scripts.event_journal_model import claim_event, settle_event

db = sqlite3.connect(sys.argv[1])
db.execute("PRAGMA synchronous=FULL")
db.execute("BEGIN IMMEDIATE")
mode, commit = sys.argv[2:]
if mode == "claim":
    if claim_event(db) is None:
        raise RuntimeError("fixture claim failed")
else:
    from scripts.event_journal_model import JournalClaim
    claim = JournalClaim("1" * 32, 1, b"one")
    outcome = {"done": True, "retry": False, "unknown": None}[mode]
    if not settle_event(db, claim, outcome):
        raise RuntimeError("fixture settlement failed")
if commit == "yes":
    db.commit()
os._exit(73)
"""


class EventJournalCrashTests(TestCase):
    """Test process exits at claim and settlement transaction boundaries."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)

    def fixture(self, mode, journal_mode, committed):
        """Create independent two-event state for each crash case."""
        path = self.path / f"{mode}-{journal_mode}-{committed}.sqlite"
        with closing(sqlite3.connect(path)) as db:
            observed = db.execute(
                f"PRAGMA journal_mode={journal_mode}"
            ).fetchone()[0]
            self.assertEqual(observed, journal_mode)
            db.execute("PRAGMA synchronous=FULL")
            db.executescript(SCHEMA)
            db.execute("BEGIN IMMEDIATE")
            self.assertTrue(offer_event(db, FIRST, b"one"))
            self.assertTrue(offer_event(db, SECOND, b"two"))
            if mode != "claim":
                self.assertEqual(claim_event(db).attempt, 1)
            db.commit()
        return path

    def abrupt_exit(self, path, mode, committed):
        """Terminate child without connection or interpreter cleanup."""
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                CHILD,
                str(path),
                mode,
                "yes" if committed else "no",
            ],
            check=False,
            timeout=15,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 73, result.stderr)

    def check_recovered(self, path, mode, committed):
        """Verify exact persisted head and fail-closed restart behavior."""
        expected = {
            "claim": "claimed",
            "done": "done",
            "retry": "queued",
            "unknown": "uncertain",
        }[mode]
        attempt = 1
        if not committed:
            expected = "queued" if mode == "claim" else "claimed"
            attempt = 0 if mode == "claim" else 1
        with closing(sqlite3.connect(path)) as db, db:
            self.assertEqual(
                db.execute("PRAGMA quick_check").fetchone(), ("ok",)
            )
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute(
                "SELECT event_id,state,attempt FROM qa_event_journal "
                "ORDER BY seq"
            ).fetchall()
            self.assertEqual(
                rows, [(FIRST, expected, attempt), (SECOND, "queued", 0)]
            )
            self.assertEqual(
                quarantine_interrupted(db), int(expected == "claimed")
            )
            work = claim_event(db)
            if expected in ("claimed", "uncertain"):
                self.assertIsNone(work)
            elif expected == "done":
                self.assertEqual((work.event_id, work.attempt), (SECOND, 1))
            else:
                self.assertEqual(
                    (work.event_id, work.attempt), (FIRST, attempt + 1)
                )

    def test_claim_process_exit(self):
        for journal_mode in ("delete", "wal"):
            for committed in (False, True):
                with self.subTest(journal=journal_mode, commit=committed):
                    path = self.fixture("claim", journal_mode, committed)
                    self.abrupt_exit(path, "claim", committed)
                    self.check_recovered(path, "claim", committed)

    def test_settlement_process_exit(self):
        for journal_mode in ("delete", "wal"):
            for mode in ("done", "retry", "unknown"):
                for committed in (False, True):
                    with self.subTest(
                        journal=journal_mode, mode=mode, commit=committed
                    ):
                        path = self.fixture(mode, journal_mode, committed)
                        self.abrupt_exit(path, mode, committed)
                        self.check_recovered(path, mode, committed)
