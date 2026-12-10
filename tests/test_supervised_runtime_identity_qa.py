"""Strict isolated runtime observation regressions."""

import copy
import json
import runpy
import unittest
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-runtime-identity-qa.py"
    )
)
NAME = "svt-runtime-qa-abcdefgh"
INV = "b" * 32


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.expected = dict(
            image_id="sha256:" + "a" * 64,
            digest="sha256:" + "d" * 64,
            commit="e" * 40,
            version="0.5.29-hw",
        )
        self.service = dict(
            Id=NAME + ".service",
            LoadState="loaded",
            ActiveState="active",
            SubState="running",
            Result="success",
            Type="exec",
            Restart="no",
            ControlPID="0",
            FragmentPath="/run/systemd/transient/" + NAME + ".service",
            InvocationID=INV,
            MainPID="123",
            ExecMainStartTimestampMonotonic="1234",
            ExecMainExitTimestampMonotonic="0",
        )
        self.prepare_values()

    def prepare_values(self):
        self.values = [
            "c" * 64,
            self.expected["image_id"],
            CORE["IMAGE"] + self.expected["digest"],
            {
                "org.opencontainers.image.revision": self.expected["commit"],
                "org.opencontainers.image.version": "v0.5.29-hw",
                "svt.qa.invocation": INV,
            },
            dict(
                Running=True,
                Status="running",
                Restarting=False,
                OOMKilled=False,
                Pid=321,
                StartedAt="2026-12-10T10:00:00Z",
            ),
            0,
            "none",
            True,
            "no",
            [],
        ]

    def test_exact_runtime(self):
        self.assertEqual(CORE["service_identity"](self.service, NAME), INV)
        raw = " ".join(json.dumps(x) for x in self.values)
        result = CORE["validate_container"](
            CORE["decode"](raw), self.expected, INV
        )
        self.assertEqual(result["container_id"], "c" * 64)

    def test_wrong_scope(self):
        with self.assertRaises(ValueError):
            CORE["unit_name"]("shelly-voltage-supervised")

    def test_service_drift(self):
        for key, value in (
            ("InvocationID", "0" * 32),
            ("MainPID", "0"),
            ("Restart", "always"),
            ("FragmentPath", "/etc/systemd/system/foreign.service"),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                CORE["service_identity"](
                    dict(self.service, **{key: value}), NAME
                )

    def test_container_drift(self):
        for idx, value in (
            (1, "sha256:" + "f" * 64),
            (5, 1),
            (6, "bridge"),
            (7, False),
            (8, "always"),
            (9, [{"Source": "/foreign"}]),
        ):
            values = copy.deepcopy(self.values)
            values[idx] = value
            with self.subTest(idx=idx), self.assertRaises(ValueError):
                CORE["validate_container"](values, self.expected, INV)

    def test_invocation_drift(self):
        self.values[3]["svt.qa.invocation"] = "e" * 32
        with self.assertRaises(ValueError):
            CORE["validate_container"](self.values, self.expected, INV)
