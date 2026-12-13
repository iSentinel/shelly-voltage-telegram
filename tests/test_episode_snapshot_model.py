"""Exercise finalized episode projection on disposable SQLite history."""

import json
import sqlite3
import unittest
from contextlib import closing
from dataclasses import FrozenInstanceError

from scripts.episode_snapshot_model import episode_interval, project_episode


def episode():
    """Return one low-voltage interval followed by recovery."""
    return {
        "phase": "L2",
        "start_at": 100,
        "last_at": 120,
        "finalized_at": 140,
        "transitions": [
            {"at": 100, "kind": "warning_low", "voltage": 200},
            {"at": 120, "kind": "recovered", "voltage": 230},
        ],
    }


class EpisodeSnapshotModelTests(unittest.TestCase):
    """Validate the projection without a monitor or transport."""

    def test_range_and_abnormal_time(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE measurements(ts, voltage, phase)")
            db.executemany(
                "INSERT INTO measurements VALUES (?,?,?)",
                [
                    (99, 100, "L2"),
                    (100, 200, "L2"),
                    (140, 230, "L2"),
                    (141, 400, "L2"),
                    (120, 300, "L1"),
                ],
            )
            db.commit()
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            row = project_episode(db, json.dumps(episode()), 150, ("L2",))
            self.assertEqual(
                (row.count, row.minimum, row.maximum), (2, 200, 230)
            )
            self.assertEqual(row.average, 215)
            self.assertEqual(row.abnormal_seconds, 20)
            self.assertEqual(row.transitions, 2)
            self.assertTrue(db.in_transaction)
            with self.assertRaises(FrozenInstanceError):
                row.count = 99

    def test_invalid_interval(self):
        for key, value in (
            ("phase", "L4"),
            ("start_at", True),
            ("last_at", 99),
            ("finalized_at", 151),
            ("finalized_at", None),
            ("last_at", float("nan")),
        ):
            with self.subTest(key=key, value=value):
                data = episode()
                data[key] = value
                self.assertIsNone(
                    episode_interval(json.dumps(data), 150, ("L2",))
                )

    def test_invalid_transitions(self):
        for key, value in (
            ("at", 99),
            ("at", 121),
            ("kind", "other"),
            ("voltage", -1),
            ("voltage", True),
        ):
            with self.subTest(key=key, value=value):
                data = episode()
                data["transitions"][1][key] = value
                self.assertIsNone(
                    episode_interval(json.dumps(data), 150, ("L2",))
                )

    def test_missing_scope_and_malformed_json(self):
        self.assertIsNone(
            episode_interval(json.dumps(episode()), 150, ("L1",))
        )
        for raw in (None, "{", "[]", " " * 65537, '"\\ud800"'):
            self.assertIsNone(episode_interval(raw, 150, ("L2",)))

    def test_requires_query_only_transaction(self):
        with closing(sqlite3.connect(":memory:")) as db:
            with self.assertRaisesRegex(
                ValueError, "read transaction required"
            ):
                project_episode(db, json.dumps(episode()), 150, ("L2",))
            db.execute("BEGIN")
            with self.assertRaisesRegex(
                ValueError, "read transaction required"
            ):
                project_episode(db, json.dumps(episode()), 150, ("L2",))
