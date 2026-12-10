"""Continuous configured lifecycle with actual locks and fixture evidence."""

import fcntl
import runpy
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = runpy.run_path(
    str(ROOT / "tests/test_supervised_config_cutover_qa.py")
)
CORE = FIXTURE["CORE"]
SWITCH = CORE["SWITCH"]
LIFE = runpy.run_path(str(ROOT / "scripts/supervised-config-lifecycle-qa.py"))
CHECK = LIFE["CHECKER"]


class EvidenceAdapter:
    """Simulate external actions while asserting both real leases are held."""

    def __init__(self, test, failure=None):
        self.test = test
        self.failure = failure
        self.calls = []

    def action(self, name):
        self.calls.append(name)
        for lock in self.test.locks:
            with (
                lock.open("rb+") as stream,
                self.test.assertRaises(BlockingIOError),
            ):
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return self.failure != name

    def start_candidate(self):
        return self.action("start")

    def native_acceptance(self):
        if not self.action("native"):
            return False
        binding = self.test.plan["native_binding"]
        invocation = "b" * 32
        return dict(
            **binding,
            pair=self.test.plan["new"].copy(),
            container_id="c" * 64,
            invocation=invocation,
            ready=True,
            delivery=dict(
                method="editMessageMedia",
                message_id=binding["message_id"],
                chat_binding=binding["chat_binding"],
                invocation=invocation,
                http_status=200,
                ok=True,
                observed_ns=time.monotonic_ns(),
                media_sha256="e" * 64,
            ),
        )

    def publish_metadata(self):
        return self.action("publish")

    def install_checker(self):
        return self.action("install")

    def resume(self, role):
        return self.action("resume-" + role)

    def checker_evidence(self):
        if not self.action("check"):
            return True
        name = "svt-checker-qa-ubnldxwl"
        signed = (
            ROOT / "systemd/shelly-voltage-update-check.service"
        ).read_bytes()
        now = datetime(2026, 12, 10, 6, 5, 19, tzinfo=timezone.utc)
        return dict(
            signed=signed,
            name=name,
            raw=CHECK["qa_unit"](signed, name),
            before=CHECK["expected_properties"](name),
            after=CHECK["expected_properties"](name, "a" * 32),
            bounds=(now, now + timedelta(seconds=1)),
            report=dict(
                checked_at=now.isoformat(),
                installed="0.5.29-hw",
                latest="0.5.29-hw",
                available=False,
                auto_install=False,
                release_url=(
                    "https://github.com/iSentinel/shelly-voltage-telegram/"
                    "releases/tag/v0.5.29-hw"
                ),
            ),
        )


@unittest.skipUnless(FIXTURE["os"].geteuid() == 0, "root fixture required")
class ConfigLifecycleTests(unittest.TestCase):
    def reset_journal(self, fixture):
        journal = fixture.root / "transaction.json"
        journal.unlink()
        SWITCH["JOURNAL"]["initialize"](
            journal, fixture.plan["token"], fixture.reviewed
        )
        SWITCH["JOURNAL"]["advance"](
            journal,
            fixture.plan["token"],
            fixture.reviewed,
            "staged",
            "preboot",
        )

    def scenario(
        self, failure=None, inactive=(), adapter_type=EvidenceAdapter
    ):
        fixture = FIXTURE["ConfigCutoverTests"]()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.plan["candidate_version"] = "0.5.29-hw"
        fixture.plan["native_binding"] = dict(
            message_id=1807,
            chat_binding="a" * 64,
            intents=fixture.plan["intents"],
            history_sha256="f" * 64,
        )
        fixture.reviewed = SWITCH["plan_digest"](fixture.plan)
        self.reset_journal(fixture)
        fixture.baseline["plan_sha256"] = fixture.reviewed
        for role in inactive:
            fixture.baseline["timers"][role]["state"] = "inactive"
        base = fixture.baseline_args[0]
        base.unlink()
        digest = CORE["ADMISSION"]["BASE"]["save"](base, fixture.baseline)
        fixture.baseline_args = (base, digest)
        adapter = adapter_type(fixture, failure)
        result = CORE["exercise"](
            fixture.root,
            fixture.plan,
            fixture.reviewed,
            fixture.baseline_args,
            fixture.collect,
            adapter,
        )
        self.assertFalse(result["production_authorized"])
        self.assertFalse(result["automatic_recovery"])
        return fixture, adapter, result

    def test_full_order(self):
        fixture, adapter, result = self.scenario()
        self.assertTrue(result["complete"])
        self.assertEqual(result["phase"], "verified")
        self.assertEqual(
            adapter.calls,
            [
                "start",
                "native",
                "publish",
                "install",
                "resume-forecast",
                "resume-backup",
                "check",
                "resume-check",
            ],
        )
        self.assertEqual(
            SWITCH["installed"](fixture.root, True), fixture.plan["new"]
        )

    def test_native_failure_forward_only(self):
        for failure in ("start", "native"):
            fixture, adapter, result = self.scenario(failure)
            self.assertFalse(result["complete"])
            self.assertEqual(result["phase"], "candidate-may-have-run")
            self.assertEqual(adapter.calls[-1], failure)
            self.assertEqual(
                SWITCH["installed"](fixture.root, True), fixture.plan["new"]
            )

    def test_auxiliary_failure(self):
        for failure in (
            "publish",
            "install",
            "resume-forecast",
            "resume-backup",
            "check",
            "resume-check",
        ):
            _, adapter, result = self.scenario(failure)
            self.assertFalse(result["complete"])
            self.assertEqual(result["phase"], "verified")
            self.assertEqual(adapter.calls[-1], failure)
            self.assertNotIn("resume-editor", adapter.calls)

    def test_inactive_baseline(self):
        _, adapter, result = self.scenario(inactive=("forecast", "check"))
        self.assertTrue(result["complete"])
        self.assertIn("check", adapter.calls)
        self.assertNotIn("resume-check", adapter.calls)
        self.assertNotIn("resume-forecast", adapter.calls)

    def test_native_config_drift(self):
        class DriftAdapter(EvidenceAdapter):
            def native_acceptance(self):
                self.action("native")
                path = self.test.root / "live/source/.env"
                path.write_text("synthetic drift")
                return True

        _, adapter, result = self.scenario(adapter_type=DriftAdapter)
        self.assertFalse(result["complete"])
        self.assertEqual(result["phase"], "candidate-may-have-run")
        self.assertEqual(adapter.calls, ["start", "native"])

    def test_stale_checker_evidence(self):
        class StaleAdapter(EvidenceAdapter):
            def checker_evidence(self):
                evidence = super().checker_evidence()
                evidence["report"]["checked_at"] = "2026-12-09T00:00:00+00:00"
                return evidence

        _, adapter, result = self.scenario(adapter_type=StaleAdapter)
        self.assertFalse(result["complete"])
        self.assertEqual(result["phase"], "verified")
        self.assertEqual(adapter.calls[-1], "check")
        self.assertNotIn("resume-check", adapter.calls)

    def test_wrong_message_or_stale_receipt(self):
        for key, value in (
            ("message_id", 1819),
            ("observed_ns", 1),
            ("method", "sendPhoto"),
            ("ok", 1),
        ):

            class BadAdapter(EvidenceAdapter):
                def native_acceptance(self):
                    evidence = super().native_acceptance()
                    evidence["delivery"][key] = value
                    return evidence

            _, adapter, result = self.scenario(adapter_type=BadAdapter)
            self.assertFalse(result["complete"])
            self.assertEqual(result["phase"], "candidate-may-have-run")
            self.assertEqual(adapter.calls, ["start", "native"])

    def test_history_or_pair_drift(self):
        for key, value in (
            ("history_sha256", "0" * 64),
            ("pair", {}),
            ("ready", 1),
            ("container_id", "d" * 64),
        ):

            class BadAdapter(EvidenceAdapter):
                def native_acceptance(self):
                    evidence = super().native_acceptance()
                    evidence[key] = value
                    return evidence

            _, adapter, result = self.scenario(adapter_type=BadAdapter)
            self.assertFalse(result["complete"])
            self.assertEqual(result["phase"], "candidate-may-have-run")
            self.assertEqual(adapter.calls, ["start", "native"])
