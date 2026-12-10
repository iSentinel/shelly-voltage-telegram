"""Strict parser and observation regression tests."""

import runpy
import unittest
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-observations.py"
    )
)


class ObservationTests(unittest.TestCase):
    """Never invoke host systemd or Docker from unit tests."""

    def test_properties(self):
        """Missing, duplicate and foreign unit evidence rejects."""
        parse = CORE["properties"]
        raw = "Id=qa.service\nLoadState=loaded\nActiveState=inactive\n"
        self.assertEqual(
            parse(raw, CORE["BASE"], "qa.service")["ActiveState"], "inactive"
        )
        for bad in (
            raw + "Id=qa.service\n",
            raw.replace("loaded", "not-found"),
            raw.replace("qa.service", "other.service"),
            raw.replace("ActiveState=inactive\n", ""),
        ):
            with self.assertRaises(ValueError):
                parse(bad, CORE["BASE"], "qa.service")

    def test_invocation(self):
        """Distinguish two failed invocations, deny unknown identity."""
        data = dict(
            ActiveState="failed",
            Result="exit-code",
            MainPID="0",
            ControlPID="0",
            InvocationID="a" * 32,
            ExecMainStartTimestampMonotonic="10",
            ExecMainExitTimestampMonotonic="12",
        )
        state = CORE["service_state"]
        before = state(data)
        data["ExecMainExitTimestampMonotonic"] = "13"
        self.assertNotEqual(before, state(data))
        data["InvocationID"] = "0" * 32
        with self.assertRaises(ValueError):
            state(data)

    def test_dormant_invocation(self):
        """Empty identity is valid only for a completely idle unused unit."""
        data = dict(
            ActiveState="inactive",
            Result="success",
            MainPID="0",
            ControlPID="0",
            InvocationID="",
            ExecMainStartTimestampMonotonic="0",
            ExecMainExitTimestampMonotonic="0",
        )
        state = CORE["service_state"]
        self.assertEqual(state(data)["invocation"], "0" * 32 + ":0:0")
        for key, value in (
            ("ActiveState", "failed"),
            ("Result", "exit-code"),
            ("MainPID", "1"),
            ("ControlPID", "1"),
            ("ExecMainStartTimestampMonotonic", "1"),
            ("ExecMainExitTimestampMonotonic", "1"),
        ):
            with self.assertRaises(ValueError):
                state(dict(data, **{key: value}))

    def test_jobs(self):
        """Empty output is valid, malformed or matching work is not idle."""
        parse = CORE["matching_jobs"]
        units = {"qa.service"}
        self.assertEqual(parse("", units), [])
        self.assertEqual(parse("1 other.service start running", units), [])
        row = "2 qa.service stop waiting"
        self.assertEqual(parse(row, units), [row])
        row = "3 shelly-voltage-updater-apply@qa.service start running"
        self.assertEqual(parse(row, units), [row])
        with self.assertRaises(ValueError):
            parse("unrecognized output", units)

    def test_exec_ids(self):
        """Exact ID and schema required, explicit null means no execs."""
        parse = CORE["exec_ids"]
        identity = "a" * 64
        self.assertEqual(parse(identity + " null", identity), [])
        self.assertEqual(
            parse(identity + ' ["' + "b" * 64 + '"]', identity), ["b" * 64]
        )
        for bad in (
            "b" * 64 + " null",
            identity + " {}",
            identity + ' ["bad"]',
        ):
            with self.assertRaises(ValueError):
                parse(bad, identity)


if __name__ == "__main__":
    unittest.main()
