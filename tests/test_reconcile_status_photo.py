"""Test an in-place Telegram status recovery using an isolated SQLite WAL."""

import argparse
import importlib.util
import json
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from scripts import github_update

SCRIPT = (
    Path(__file__).resolve().parents[1] / "scripts/reconcile-status-photo.py"
)
SPEC = importlib.util.spec_from_file_location("svt_status_repair", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
REPAIR = importlib.util.module_from_spec(SPEC)
with patch.dict(sys.modules, {"github_update": github_update}):
    SPEC.loader.exec_module(REPAIR)

PHASES = ("L1", "L2", "L3")
PHOTO = "1222"


class StatusReconciliationTests(unittest.TestCase):
    """Preserve the live message and its history while retiring old intent."""

    def setUp(self) -> None:
        """Create a settled episode with committed rows still in the WAL."""
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        self.db = root / "monitor.sqlite3"
        self.backup = root / "before.sqlite3"
        self.open = sqlite3.connect(self.db, timeout=2)
        self.addCleanup(self.open.close)
        self.open.executescript(
            "PRAGMA journal_mode=WAL; PRAGMA wal_autocheckpoint=0;"
            "CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);"
            "CREATE TABLE outages(ended_at REAL);"
            "CREATE TABLE measurements(ts REAL, voltage REAL, phase TEXT);"
        )
        now = time.time()
        recovered = now - 1200
        self.meta = self.settled_metadata(now, recovered)
        with self.open:
            self.open.executemany(
                "INSERT INTO meta VALUES (?, ?)", self.meta.items()
            )
            self.open.executemany(
                "INSERT INTO measurements VALUES (?, 222, ?)",
                ((now, phase) for phase in PHASES),
            )

    def settled_metadata(self, now: float, recovered: float) -> dict:
        """Return metadata for a matched and settled recovery fixture."""
        return {
            "telegram_status_message_id": PHOTO,
            "telegram_status_media_identity": f"photo:-101:{PHOTO}",
            "telegram_graphic_publish_pending": f"-101:{PHOTO}",
            "telegram_recovery_rotation_pending_at": str(now - 3600),
            "voltage_recovery_stable_since": str(recovered),
            "voltage_status_edit_window_started_at": str(now - 1350),
            "last_voltage_event": json.dumps(
                {
                    "kind": "recovered",
                    "phase": "L2",
                    "timestamp": recovered,
                }
            ),
            "voltage_episode": json.dumps(
                {
                    "last_at": recovered,
                    "finalized_at": recovered + 450,
                    "transitions": [{"kind": "recovered", "at": recovered}],
                }
            ),
            "voltage_transition_history": '{"history":"keep"}',
            **{
                f"voltage_detector_{phase}": '{"level":"normal","low":false}'
                for phase in PHASES
            },
        }

    def repair(self, fingerprint: str | None = None) -> None:
        """Act on the fixture, substituting only the systemd fence check."""
        args = argparse.Namespace(
            db=self.db,
            confirmed_photo=PHOTO,
            backup=self.backup,
            expect_fingerprint=fingerprint
            or REPAIR.inspect(self.open, PHOTO, PHASES),
        )
        with patch.object(REPAIR, "require_stopped_writers"):
            REPAIR.commit_repair(args, PHASES)

    def test_preserves_photo_and_wal_history(self) -> None:
        """A verified repair preserves committed rows and audit metadata."""
        self.repair()
        kept = self.meta.keys() - set(REPAIR.RETIRE_KEYS)
        expected = {key: self.meta[key] for key in kept}
        self.assertEqual(
            dict(self.open.execute("SELECT * FROM meta")), expected
        )
        with closing(sqlite3.connect(self.backup)) as archived:
            self.assertEqual(
                dict(archived.execute("SELECT * FROM meta")), self.meta
            )
            sql = "SELECT * FROM measurements ORDER BY phase"
            self.assertEqual(
                archived.execute(sql).fetchall(),
                self.open.execute(sql).fetchall(),
            )
        self.assertEqual(self.backup.stat().st_mode & 0o777, 0o600)

    def test_refuses_different_binding(self) -> None:
        """An inspection cannot use a different message or omit phases."""
        with self.assertRaisesRegex(ValueError, "stored status ID"):
            REPAIR.inspect(self.open, "1223", PHASES)
        with self.assertRaisesRegex(ValueError, "stored detectors"):
            REPAIR.inspect(self.open, PHOTO, ("L1",))
        self.assertFalse(self.backup.exists())

    def test_refuses_stale_fingerprint(self) -> None:
        """A previously inspected version cannot replace changed state."""
        fingerprint = REPAIR.inspect(self.open, PHOTO, PHASES)
        with self.open:
            self.open.execute(
                "UPDATE meta SET value=? WHERE key=?",
                (
                    str(time.time() - 2),
                    "telegram_recovery_rotation_pending_at",
                ),
            )
        with self.assertRaisesRegex(ValueError, "changed since inspection"):
            self.repair(fingerprint)
        self.assertFalse(self.backup.exists())
        self.assertIn(
            "voltage_episode", dict(self.open.execute("SELECT * FROM meta"))
        )

    def test_refuses_to_replace_backup(self) -> None:
        """Protect an existing backup and leave the original state intact."""
        self.backup.write_bytes(b"earlier rescue")
        with self.assertRaises(FileExistsError):
            self.repair()
        self.assertEqual(self.backup.read_bytes(), b"earlier rescue")
        self.assertEqual(
            dict(self.open.execute("SELECT * FROM meta")), self.meta
        )

    def handoff_intent(self):
        """Describe only a synthetic same-channel PHOTO transition."""
        return REPAIR.HandoffIntent(PHOTO, "1223", "-101", PHASES, "a" * 64)

    def handoff_plan(self, intent=None):
        """Inspect a single WAL snapshot without a write."""
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("BEGIN")
            return REPAIR.inspect_handoff(db, intent or self.handoff_intent())

    def run_handoff(self, intent=None, fingerprint=None):
        """Call the source transaction only on the disposable fixture."""
        intent = intent or self.handoff_intent()
        fingerprint = fingerprint or self.handoff_plan(intent).fingerprint
        return REPAIR.commit_handoff(self.db, self.backup, intent, fingerprint)

    def assert_original_state(self):
        """Prove the failed handoff kept all original metadata."""
        self.assertEqual(
            dict(self.open.execute("SELECT * FROM meta")), self.meta
        )

    def test_handoff_binds_destination_channel_and_evidence(self):
        """The plan is specific to all intent and recovery inputs."""
        intent = self.handoff_intent()
        plan = self.handoff_plan(intent)
        for revised in (
            intent._replace(new_photo="1224"),
            intent._replace(evidence_sha256="b" * 64),
        ):
            self.assertNotEqual(
                self.handoff_plan(revised).fingerprint, plan.fingerprint
            )
        for revised in (
            intent._replace(channel="-102"),
            intent._replace(new_photo=PHOTO),
            intent._replace(new_photo="1221"),
            intent._replace(new_photo="0"),
            intent._replace(evidence_sha256="bad"),
            intent._replace(phases=("L1",)),
        ):
            with self.subTest(revised=revised), self.assertRaises(ValueError):
                self.handoff_plan(revised)
        self.assertFalse(self.backup.exists())
        self.assert_original_state()

    def test_handoff_plan_requires_transaction(self):
        """Never construct an identity from separate SQLite snapshots."""
        with self.assertRaisesRegex(ValueError, "SQLite snapshot"):
            REPAIR.inspect_handoff(self.open, self.handoff_intent())

    def test_handoff_transaction_preserves_history_and_backup(self):
        """Commit exactly the new identity and retain committed WAL history."""
        samples = self.open.execute(
            "SELECT * FROM measurements ORDER BY phase"
        ).fetchall()
        with patch.object(REPAIR, "require_stopped_writers") as fence:
            self.run_handoff()
        self.assertEqual(fence.call_count, 3)
        expected = {
            k: v for k, v in self.meta.items() if k not in REPAIR.RETIRE_KEYS
        }
        expected["telegram_status_message_id"] = "1223"
        expected["telegram_status_media_identity"] = "photo:-101:1223"
        self.assertEqual(
            dict(self.open.execute("SELECT * FROM meta")), expected
        )
        with closing(sqlite3.connect(self.backup)) as saved:
            self.assertEqual(
                dict(saved.execute("SELECT * FROM meta")), self.meta
            )
            self.assertEqual(
                saved.execute("PRAGMA quick_check").fetchone(), ("ok",)
            )
            self.assertEqual(
                saved.execute(
                    "SELECT * FROM measurements ORDER BY phase"
                ).fetchall(),
                samples,
            )
        self.assertEqual(
            self.open.execute(
                "SELECT * FROM measurements ORDER BY phase"
            ).fetchall(),
            samples,
        )

    def test_handoff_blocks_mismatched_plan_before_backup(self):
        """A new destination cannot use the old destination's plan."""
        plan = self.handoff_plan()
        with (
            patch.object(REPAIR, "require_stopped_writers"),
            self.assertRaisesRegex(ValueError, "plan changed"),
        ):
            self.run_handoff(
                self.handoff_intent()._replace(new_photo="1224"),
                plan.fingerprint,
            )
        self.assertFalse(self.backup.exists())
        self.assert_original_state()

    def test_handoff_rolls_back_if_writer_reappears(self):
        """The final writer check fails after SQL and rolls back all keys."""
        with (
            patch.object(
                REPAIR,
                "require_stopped_writers",
                side_effect=[None, None, ValueError("editor reappeared")],
            ),
            self.assertRaisesRegex(ValueError, "editor reappeared"),
        ):
            self.run_handoff()
        self.assertTrue(self.backup.is_file())
        self.assert_original_state()

    def test_handoff_blocks_live_db(self):
        """The new transaction is not enabled for the production path."""
        with (
            patch.object(REPAIR, "LIVE_DB", self.db),
            patch.object(REPAIR, "require_stopped_writers") as fence,
            self.assertRaisesRegex(ValueError, "not enabled"),
        ):
            self.run_handoff()
        fence.assert_not_called()
        self.assertFalse(self.backup.exists())
        self.assert_original_state()

    def test_handoff_blocks_pending_text_and_stale_metadata(self):
        """Preserve unresolved text and refuse a changed recovery state."""
        plan = self.handoff_plan()
        with self.open:
            self.open.execute(
                "INSERT INTO meta VALUES (?,?)",
                ("telegram_legacy_text_confirm_pending", "uncertain"),
            )
        with (
            patch.object(REPAIR, "require_stopped_writers"),
            self.assertRaisesRegex(ValueError, "text confirmation"),
        ):
            self.run_handoff(fingerprint=plan.fingerprint)
        self.assertFalse(self.backup.exists())
        self.assertEqual(
            dict(self.open.execute("SELECT * FROM meta")),
            {**self.meta, "telegram_legacy_text_confirm_pending": "uncertain"},
        )

    def run_handoff_cli(self, *flags):
        """Exercise the actual CLI without enabling its live apply path."""
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--db",
                str(self.db),
                "--confirmed-photo",
                PHOTO,
                "--phases",
                *PHASES,
                "--proposed-photo",
                "1223",
                "--confirmed-channel",
                "-101",
                "--review-evidence-sha256",
                "a" * 64,
                *flags,
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    def test_handoff_rejects_changed_recovery_state(self):
        """A matching intent cannot authorize a changed SQLite snapshot."""
        plan = self.handoff_plan()
        with self.open:
            self.open.execute(
                "UPDATE meta SET value=? WHERE key=?",
                ("1", "telegram_recovery_rotation_pending_at"),
            )
        changed = dict(self.open.execute("SELECT * FROM meta"))
        with (
            patch.object(REPAIR, "require_stopped_writers"),
            self.assertRaisesRegex(ValueError, "plan changed"),
        ):
            self.run_handoff(fingerprint=plan.fingerprint)
        self.assertEqual(
            dict(self.open.execute("SELECT * FROM meta")), changed
        )
        self.assertFalse(self.backup.exists())

    def test_handoff_preserves_existing_rescue(self):
        """Reject overwriting a rescue without changing current metadata."""
        self.backup.write_bytes(b"earlier rescue")
        with (
            patch.object(REPAIR, "require_stopped_writers"),
            self.assertRaises(FileExistsError),
        ):
            self.run_handoff()
        self.assertEqual(self.backup.read_bytes(), b"earlier rescue")
        self.assert_original_state()

    def test_handoff_refuses_active_writer_before_backup(self):
        """Do not take a rescue snapshot with a competing editor active."""
        with (
            patch.object(
                REPAIR,
                "require_stopped_writers",
                side_effect=ValueError("editor active"),
            ),
            self.assertRaisesRegex(ValueError, "editor active"),
        ):
            self.run_handoff()
        self.assertFalse(self.backup.exists())
        self.assert_original_state()

    def test_handoff_cli_is_read_only(self):
        """A plan records evidence digest, never authorization or channel."""
        result = self.run_handoff_cli("--inspect")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "HANDOFF_PLAN_ONLY")
        self.assertEqual(
            report["fingerprint"], self.handoff_plan().fingerprint
        )
        self.assertFalse(report["evidence_authenticity_verified"])
        self.assertFalse(report["handoff_authorized"])
        self.assertFalse(report["database_modified"])
        self.assertNotIn("-101", result.stdout)
        self.assert_original_state()

    def test_handoff_cli_refuses_apply(self):
        """Handoff flags cannot reach the existing production apply mode."""
        result = self.run_handoff_cli(
            "--apply",
            "--backup",
            str(self.backup),
            "--expect-fingerprint",
            "a" * 64,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("handoff requires inspect", result.stderr)
        self.assertFalse(self.backup.exists())
        self.assert_original_state()

    def test_incident_mirror_blocks_repair(self) -> None:
        """Reject both a scheduled mirror and an in-flight mirror edit."""
        for unit in (
            "shelly-incident-mirror.timer",
            "shelly-incident-mirror.service",
        ):
            for state in ("active", "activating", "unknown", "failed"):
                with self.subTest(unit=unit, state=state):
                    self.assert_mirror_blocks_repair(unit, state)

    def assert_mirror_blocks_repair(self, unit, state) -> None:
        """Use a real fence check and prove that no repair was attempted."""
        args = argparse.Namespace(
            db=self.db,
            confirmed_photo=PHOTO,
            backup=self.backup,
            expect_fingerprint=REPAIR.inspect(self.open, PHOTO, PHASES),
        )

        def output(*command):
            if command[-1] == unit:
                return state
            return "inactive" if command[0] == "systemctl" else "exited|no"

        with (
            patch.object(REPAIR, "output_of", side_effect=output),
            self.assertRaisesRegex(ValueError, "temporary photo editor"),
        ):
            REPAIR.commit_repair(args, PHASES)
        self.assertFalse(self.backup.exists())
        self.assertEqual(
            dict(self.open.execute("SELECT * FROM meta")), self.meta
        )

    def test_refuses_active_writer(self) -> None:
        """An active writer aborts before opening a repair snapshot."""
        args = argparse.Namespace(
            db=self.db,
            confirmed_photo=PHOTO,
            backup=self.backup,
            expect_fingerprint=REPAIR.inspect(self.open, PHOTO, PHASES),
        )
        with (
            patch.object(
                REPAIR,
                "require_stopped_writers",
                side_effect=ValueError("running"),
            ),
            self.assertRaisesRegex(ValueError, "running"),
        ):
            REPAIR.commit_repair(args, PHASES)
        self.assertFalse(self.backup.exists())
