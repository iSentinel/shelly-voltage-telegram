"""Kernel-backed probe identity validation regressions."""

import copy
import os
import runpy
import subprocess
import sys
import unittest
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-supervisor-binding-qa.py"
    )
)
NAME = "svt-runtime-qa-abcdefgh"


class SupervisorBindingTests(unittest.TestCase):
    def setUp(self):
        self.expected = {"digest": "sha256:" + "a" * 64}
        self.runtime = dict(
            pid=321, container_id="b" * 64, invocation="c" * 32
        )
        clock = os.readlink("/proc/self/ns/time")
        group = "/system.slice/" + NAME + ".service"
        self.service = dict(
            MainPID="123", ControlGroup=group, InvocationID="c" * 32
        )
        self.launcher = dict(
            identity=(123, 100, clock),
            cgroup="0::" + group,
            status=dict(Uid=["0"] * 4, Gid=["0"] * 4),
            pidns="pid:[1]",
            argv=CORE["launcher_argv"](NAME, self.expected, "c" * 32),
        )
        self.worker = dict(
            identity=(321, 101, clock),
            cgroup="0::/system.slice/docker-" + "b" * 64 + ".scope",
            status=dict(
                Uid=["10001"] * 4,
                Gid=["10001"] * 4,
                NSpid=["321", "1"],
                CapEff=["0000000000000000"],
                NoNewPrivs=["1"],
            ),
            pidns="pid:[2]",
            argv=("python", *CORE["PROBE"]),
        )

    def test_exact_mapping(self):
        CORE["validate_launcher"](
            self.service, self.launcher, NAME, self.expected
        )
        self.assertEqual(
            CORE["validate_worker"](self.runtime, self.worker, self.launcher),
            (321, 10001, 10001),
        )

    def test_foreign_launcher(self):
        for key, value in (
            ("argv", ("docker", "exec")),
            ("cgroup", "0::/other"),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                CORE["validate_launcher"](
                    self.service,
                    dict(self.launcher, **{key: value}),
                    NAME,
                    self.expected,
                )

    def test_worker_drift(self):
        for key, value in (
            ("cgroup", "0::/other"),
            ("pidns", "pid:[1]"),
            ("identity", (321, 101, "time:[0]")),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                CORE["validate_worker"](
                    self.runtime,
                    dict(self.worker, **{key: value}),
                    self.launcher,
                )

    def test_worker_privilege_drift(self):
        for key, value in (
            ("Uid", ["0"] * 4),
            ("NSpid", ["321", "2"]),
            ("NoNewPrivs", ["0"]),
            ("CapEff", ["1"]),
        ):
            worker = copy.deepcopy(self.worker)
            worker["status"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                CORE["validate_worker"](self.runtime, worker, self.launcher)

    def test_pidfd_exit(self):
        child = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(20)"]
        )
        try:
            fd = os.pidfd_open(child.pid)
            try:
                CORE["require_live"](fd)
                child.terminate()
                child.wait(timeout=5)
                with self.assertRaises(ValueError):
                    CORE["require_live"](fd)
            finally:
                os.close(fd)
        finally:
            if child.poll() is None:
                child.kill()
            child.wait(timeout=5)
