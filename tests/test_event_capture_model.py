"""Verify transaction boundaries and process exit on disposable fixtures."""

import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from unittest import TestCase

from scripts.event_capture_model import CAPTURE_SCHEMA, capture_event
from scripts.event_journal_model import MAX_PENDING, SCHEMA

FIRST = "1" * 32
SECOND = "2" * 32


class EventCaptureModelTests(TestCase):
    """Keep the detector and event admission in the same transaction."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "capture.sqlite"
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript(SCHEMA + CAPTURE_SCHEMA)

    def test_replay_does_not_rewind_detector(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.assertTrue(capture_event(db, FIRST, "L1", b"a", b"low"))
            self.assertTrue(capture_event(db, SECOND, "L1", b"b", b"ok"))
            self.assertTrue(capture_event(db, FIRST, "L1", b"a", b"low"))
            self.assertEqual(
                db.execute("SELECT event_id FROM qa_detector").fetchone(),
                (SECOND,),
            )
            with self.assertRaises(ValueError):
                capture_event(db, FIRST, "L1", b"a", b"different")

    def test_overflow_preserves_detector(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for n in range(MAX_PENDING):
                self.assertTrue(
                    capture_event(db, f"{n:032x}", "L2", b"a", b"low")
                )
            self.assertFalse(capture_event(db, FIRST, "L2", b"b", b"ok"))
            self.assertEqual(
                db.execute("SELECT detector FROM qa_detector").fetchone(),
                (b"low",),
            )

    def test_detector_failure_rolls_back_admission(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "CREATE TRIGGER qa_fail BEFORE INSERT ON qa_detector "
                "BEGIN SELECT RAISE(ABORT,'fixture'); END"
            )
            db.execute("BEGIN IMMEDIATE")
            with self.assertRaises(sqlite3.IntegrityError):
                capture_event(db, FIRST, "L1", b"a", b"low")
            self.assertEqual(
                db.execute("SELECT count(*) FROM qa_event_journal").fetchone(),
                (0,),
            )
            self.assertTrue(db.in_transaction)

    def test_process_exit_before_and_after_commit(self):
        program = (
            "import os, sqlite3, sys\n"
            "from scripts.event_capture_model import capture_event\n"
            "db=sqlite3.connect(sys.argv[1])\n"
            "db.execute('PRAGMA synchronous=FULL')\n"
            "db.execute('BEGIN IMMEDIATE')\n"
            "capture_event(db, '1'*32, 'L1', b'a', b'low')\n"
            "if sys.argv[2]=='commit': db.commit()\n"
            "os._exit(73)\n"
        )
        for mode, count in (("rollback", 0), ("commit", 1)):
            with self.subTest(mode=mode):
                result = subprocess.run(
                    [sys.executable, "-c", program, str(self.path), mode],
                    check=False,
                    timeout=15,
                )
                self.assertEqual(result.returncode, 73)
                with closing(sqlite3.connect(self.path)) as db:
                    for table in ("qa_event_journal", "qa_detector"):
                        self.assertEqual(
                            db.execute(
                                f"SELECT count(*) FROM {table}"
                            ).fetchone(),
                            (count,),
                        )
                    self.assertEqual(
                        db.execute("PRAGMA quick_check").fetchone(), ("ok",)
                    )

    def test_capture_budget_preserves_state(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.assertTrue(capture_event(db, FIRST, "L1", b"a", b"low"))
            with self.assertRaises(ValueError):
                capture_event(db, SECOND, "L1", b"x" * 4096, b"ok")
            self.assertEqual(
                db.execute("SELECT count(*) FROM qa_event_journal").fetchone(),
                (1,),
            )
            self.assertEqual(
                db.execute("SELECT event_id FROM qa_detector").fetchone(),
                (FIRST,),
            )
