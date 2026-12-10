"""Join actual SQLite snapshots and synthetic transport observations."""

import copy
import json
import runpy
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = runpy.run_path(str(ROOT / "scripts/supervised-native-observer-qa.py"))
SCHEMA = runpy.run_path(
    str(ROOT / "tests/test_supervised_history_prefix_qa.py")
)["SCHEMA"]


class ObserverTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.paths = tuple(Path(folder.name) / n for n in ("old", "new"))
        self.key = b"q" * 32
        self.target = (1807, "-100123")
        self.pair = dict.fromkeys(
            ("source", "receipt", "override", "unit"), "a" * 64
        )
        self.runtime = dict(
            pair=self.pair,
            container_id="c" * 64,
            invocation="b" * 32,
            ready=True,
        )
        for path in self.paths:
            with closing(sqlite3.connect(path)) as db, db:
                db.executescript(SCHEMA)
                db.execute(
                    "CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT)"
                )
                db.executemany(
                    "INSERT INTO meta VALUES (?,?)",
                    zip(
                        CORE["KEYS"][:4],
                        ("1807", "photo:-100123:1807", "-100123:1807", "100"),
                    ),
                )
        self.expected = CORE["baseline"](
            self.paths[0], self.key, self.target, 105
        )
        self.prepare_transport()

    def prepare_transport(self):
        self.transport = [
            "editMessageMedia",
            dict(
                chat_id="-100123",
                message_id="1807",
                media=json.dumps(
                    dict(type="photo", media="attach://photo", caption="QA")
                ),
            ),
            CORE["RECEIPT"]["PNG"] + b"fixture",
            200,
            dict(
                ok=True,
                result=dict(
                    message_id=1807,
                    chat={"id": -100123},
                    photo=[{"file_id": "fixture"}],
                    caption="QA",
                ),
            ),
            100,
            "b" * 32,
        ]

    def change(self, path, sql):
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript(sql)

    def observe(self, runtime=None):
        return CORE["observe"](
            self.paths,
            self.key,
            self.target,
            (105, 110),
            (99, 101),
            self.expected,
            self.pair,
            "d" * 64,
            runtime or (lambda: copy.deepcopy(self.runtime)),
            self.transport,
        )

    def test_append_acceptance(self):
        self.change(
            self.paths[1], "INSERT INTO measurements VALUES(4,106,220,50,'L1')"
        )
        result = self.observe()
        self.assertEqual(
            result["history_sha256"], self.expected["history_sha256"]
        )
        self.assertNotIn("-100123", repr(result))
        self.assertNotIn("fixture", repr(result))

    def test_pending_changed(self):
        self.change(
            self.paths[1],
            "UPDATE meta SET value='101' "
            "WHERE key='telegram_recovery_rotation_pending_at'",
        )
        with self.assertRaises(ValueError):
            self.observe()

    def test_rebound_status(self):
        self.change(
            self.paths[1],
            "UPDATE meta SET value='1819' "
            "WHERE key='telegram_status_message_id'",
        )
        with self.assertRaises(ValueError):
            self.observe()

    def test_both_snapshots_modified(self):
        for path in self.paths:
            self.change(path, "UPDATE measurements SET voltage=219 WHERE id=1")
        with self.assertRaises(ValueError):
            self.observe()

    def test_history_drift(self):
        self.change(self.paths[1], "DELETE FROM measurements WHERE id=1")
        with self.assertRaises(ValueError):
            self.observe()

    def test_runtime_drift(self):
        observations = iter(
            (self.runtime, dict(self.runtime, invocation="e" * 32))
        )
        with self.assertRaises(ValueError):
            self.observe(lambda: next(observations))

    def test_transport_invocation_drift(self):
        self.transport[-1] = "e" * 32
        with self.assertRaises(ValueError):
            self.observe()

    def test_http_error(self):
        self.transport[3] = 500
        with self.assertRaises(ValueError):
            self.observe()
