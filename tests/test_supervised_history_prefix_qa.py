"""SQLite retained-prefix regressions using disposable databases."""

import runpy
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-history-prefix-qa.py"
    )
)
SCHEMA = """
CREATE TABLE measurements(id INTEGER PRIMARY KEY, ts REAL, voltage REAL,
 frequency REAL, phase TEXT);
CREATE TABLE outages(id INTEGER PRIMARY KEY, started_at REAL,
 ended_at REAL, phase TEXT);
CREATE TABLE hourly_aggregates(phase TEXT,hour_ts REAL,samples INTEGER,
 min_v REAL,max_v REAL,avg_v REAL,PRIMARY KEY(phase,hour_ts));
INSERT INTO measurements VALUES(1,100,220,50,'L1'),(3,101,221,50,'L2');
INSERT INTO outages VALUES(1,90,95,'L1'),(2,99,NULL,'L2');
INSERT INTO hourly_aggregates VALUES('L1',0,2,220,221,220.5);
"""


class HistoryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.old = Path(folder.name) / "old.sqlite"
        self.new = Path(folder.name) / "new.sqlite"
        for path in (self.old, self.new):
            with closing(sqlite3.connect(path)) as db, db:
                db.executescript(SCHEMA)

    def change(self, sql):
        with closing(sqlite3.connect(self.new)) as db, db:
            db.executescript(sql)

    def inspect(self):
        return CORE["inspect"](self.old, self.new, (105, 110))

    def test_append_and_close(self):
        original = self.inspect()
        self.change("""
            INSERT INTO measurements VALUES(4,106,222,50,'L1');
            UPDATE outages SET ended_at=107 WHERE id=2;
            INSERT INTO outages VALUES(3,108,NULL,'L3');
            INSERT INTO hourly_aggregates VALUES('L2',0,1,220,220,220);
        """)
        self.assertEqual(self.inspect(), original)

    def test_prefix_update(self):
        self.change("UPDATE measurements SET voltage=219 WHERE id=1")
        with self.assertRaises(ValueError):
            self.inspect()

    def test_prune(self):
        self.change("DELETE FROM measurements WHERE id=1")
        with self.assertRaises(ValueError):
            self.inspect()

    def test_insert_inside_prefix(self):
        self.change("INSERT INTO measurements VALUES(2,100,220,50,'L1')")
        with self.assertRaises(ValueError):
            self.inspect()

    def test_outage_rewrite(self):
        self.change("UPDATE outages SET ended_at=107 WHERE id=1")
        with self.assertRaises(ValueError):
            self.inspect()

    def test_outage_close_outside_window(self):
        self.change("UPDATE outages SET ended_at=104 WHERE id=2")
        with self.assertRaises(ValueError):
            self.inspect()

    def test_rollup_change(self):
        self.change("UPDATE hourly_aggregates SET samples=3")
        with self.assertRaises(ValueError):
            self.inspect()
