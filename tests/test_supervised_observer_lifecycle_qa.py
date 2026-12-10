"""Exercise observer inside the actual configured dual-lock lifecycle."""

import runpy
import shutil
import sqlite3
import time
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIFE = runpy.run_path(
    str(ROOT / "tests/test_supervised_config_lifecycle_qa.py")
)
FIXTURE = LIFE["FIXTURE"]
CORE = LIFE["CORE"]
SWITCH = LIFE["SWITCH"]
OBSERVER = runpy.run_path(
    str(ROOT / "scripts/supervised-observer-lifecycle-qa.py")
)
NATIVE = OBSERVER["CORE"]
TEST = runpy.run_path(
    str(ROOT / "tests/test_supervised_native_observer_qa.py")
)


class Adapter(LIFE["EvidenceAdapter"]):
    """Observe only synthetic service actions under both real leases."""

    def __init__(self, fixture, fault):
        super().__init__(fixture)
        self.fault = fault
        self.runtime_calls = 0

    def observer_context(self):
        self.action("context")
        return b"q" * 32, (1807, "-100123")

    def start_candidate(self):
        self.action("start")
        path = self.test.root / "observer-post.sqlite"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("INSERT INTO measurements VALUES(4,106,220,50,'L1')")
            if self.fault == "history":
                db.execute("DELETE FROM measurements WHERE id=1")
            if self.fault == "intent":
                db.execute(
                    "UPDATE meta SET value='bad' WHERE key=?",
                    (NATIVE["KEYS"][3],),
                )
        return True

    def capture_transport(self):
        self.action("capture")
        transport = self.test.observer_fixture.transport.copy()
        transport[-2] = time.monotonic_ns()
        if self.fault == "http":
            transport[3] = 500
        if self.fault == "stale":
            transport[-2] = 1
        return transport

    def observe_runtime(self):
        self.action("runtime")
        self.runtime_calls += 1
        if self.fault == "late-intent" and self.runtime_calls == 2:
            path = self.test.root / "observer-post.sqlite"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute(
                    "UPDATE meta SET value=? WHERE key=?",
                    ("late", NATIVE["KEYS"][3]),
                )
        invocation = "b" * 32
        if self.fault == "runtime" and self.runtime_calls == 2:
            invocation = "e" * 32
        return dict(
            pair=self.test.plan["new"].copy(),
            container_id="c" * 64,
            invocation=invocation,
            ready=True,
        )

    def native_acceptance(self):
        raise AssertionError("supplied native result must not be called")


@unittest.skipUnless(FIXTURE["os"].geteuid() == 0, "root fixture required")
class ObserverLifecycleTests(unittest.TestCase):
    def fixture(self):
        fixture = FIXTURE["ConfigCutoverTests"]()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        observer = TEST["ObserverTests"]()
        observer.setUp()
        self.addCleanup(observer.doCleanups)
        fixture.observer_fixture = observer
        shutil.copyfile(observer.paths[0], fixture.root / "database")
        post = fixture.root / "observer-post.sqlite"
        shutil.copyfile(observer.paths[1], post)
        post.chmod(0o600)
        fixture.plan.update(
            observer_mode="sqlite-transport-v1",
            observer_post_id=SWITCH["identity"](post),
            database_sha=SWITCH["digest"](fixture.root / "database"),
            candidate_version="0.5.29-hw",
            native_binding=observer.expected,
            intents=observer.expected["intents"],
        )
        fixture.plan["admission"] = CORE["admission_plan"](fixture.plan)
        fixture.reviewed = SWITCH["plan_digest"](fixture.plan)
        LIFE["ConfigLifecycleTests"]().reset_journal(fixture)
        fixture.baseline["plan_sha256"] = fixture.reviewed
        base = fixture.baseline_args[0]
        base.unlink()
        digest = CORE["ADMISSION"]["BASE"]["save"](base, fixture.baseline)
        fixture.baseline_args = (base, digest)
        return fixture

    def scenario(self, fault=None):
        fixture = self.fixture()
        adapter = Adapter(fixture, fault)
        result = CORE["exercise"](
            fixture.root,
            fixture.plan,
            fixture.reviewed,
            fixture.baseline_args,
            fixture.collect,
            adapter,
        )
        self.assertFalse(result["production_authorized"])
        return fixture, adapter, result

    def test_full_observer(self):
        fixture, adapter, result = self.scenario()
        self.assertTrue(result["complete"])
        self.assertEqual(result["phase"], "verified")
        self.assertEqual(
            adapter.calls[:5],
            ["context", "start", "capture", "runtime", "runtime"],
        )
        self.assertEqual(
            SWITCH["installed"](fixture.root, True), fixture.plan["new"]
        )

    def test_faults_forward_only(self):
        for fault in (
            "history",
            "intent",
            "http",
            "stale",
            "runtime",
            "late-intent",
        ):
            with self.subTest(fault=fault):
                fixture, adapter, result = self.scenario(fault)
                self.assertFalse(result["complete"])
                self.assertEqual(result["phase"], "candidate-may-have-run")
                self.assertNotIn("publish", adapter.calls)
                self.assertEqual(
                    SWITCH["installed"](fixture.root, True),
                    fixture.plan["new"],
                )

    def test_baseline_drift_preboot(self):
        fixture = self.fixture()
        adapter = Adapter(fixture, None)
        path = fixture.root / "observer-post.sqlite"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("DELETE FROM measurements")
        with self.assertRaises(ValueError):
            CORE["exercise"](
                fixture.root,
                fixture.plan,
                fixture.reviewed,
                fixture.baseline_args,
                fixture.collect,
                adapter,
            )
        self.assertEqual(adapter.calls, ["context"])
        self.assertEqual(
            SWITCH["phase"](fixture.root, fixture.plan, fixture.reviewed),
            "preboot",
        )
