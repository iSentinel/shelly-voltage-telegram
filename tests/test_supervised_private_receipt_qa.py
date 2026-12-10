"""Linux private receipt channel tests with real kernel credentials."""

import copy
import json
import os
import runpy
import socket
import struct
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-private-receipt-qa.py"
    )
)


class PrivateReceiptTests(unittest.TestCase):
    def setUp(self):
        self.reader, self.writer = CORE["channel"]()
        self.addCleanup(self.reader.close)
        self.addCleanup(self.writer.close)
        self.start = time.monotonic_ns()
        self.expected = dict(
            nonce="a" * 64,
            instance="b" * 32,
            invocation="c" * 32,
            message_id=1807,
            chat_binding="d" * 64,
        )
        self.receipt = dict(
            self.expected,
            method="editMessageMedia",
            http_status=200,
            ok=True,
            observed_ns=self.start,
            media_sha256="e" * 64,
        )
        self.peer = (os.getpid(), os.getuid(), os.getgid())

    def receiver(self, peer=None):
        return CORE["Receiver"](
            self.reader,
            peer or self.peer,
            self.expected,
            self.start,
            self.start + 2_000_000_000,
        )

    def send(self, value=None):
        self.writer.send(
            json.dumps(self.receipt if value is None else value).encode()
        )

    def test_actual_credentials(self):
        receiver = self.receiver()
        CORE["send_receipt"](
            self.writer,
            SimpleNamespace(take_native_receipt=lambda: self.receipt),
        )
        result = receiver.receive()
        self.assertEqual(result["media_sha256"], self.receipt["media_sha256"])
        self.assertNotIn("nonce", result)
        with self.assertRaises(ValueError):
            receiver.receive()

    def test_wrong_nonce_consumes(self):
        receiver = self.receiver()
        self.send(dict(self.receipt, nonce="f" * 64))
        with self.assertRaises(ValueError):
            receiver.receive()
        with self.assertRaises(ValueError):
            receiver.receive()

    def test_wrong_kernel_credentials(self):
        receiver = self.receiver(
            (self.peer[0], self.peer[1] + 1, self.peer[2])
        )
        self.send()
        with self.assertRaises(ValueError):
            receiver.receive()

    def test_duplicate_fields(self):
        receiver = self.receiver()
        self.writer.send(b'{"nonce":"a","nonce":"b"}')
        with self.assertRaises(ValueError):
            receiver.receive()

    def test_oversized_packet(self):
        receiver = self.receiver()
        self.writer.send(b"x" * (CORE["MAX_PACKET"] + 1))
        with self.assertRaises(ValueError):
            receiver.receive()

    def test_unexpected_descriptor_closed(self):
        receiver = self.receiver()
        fd = os.open("/dev/null", os.O_RDONLY)
        try:
            before = len(os.listdir("/proc/self/fd"))
            self.writer.sendmsg(
                [json.dumps(self.receipt).encode()],
                [(socket.SOL_SOCKET, socket.SCM_RIGHTS, struct.pack("i", fd))],
            )
            with self.assertRaises(ValueError):
                receiver.receive()
            self.assertEqual(len(os.listdir("/proc/self/fd")), before - 1)
        finally:
            os.close(fd)

    def test_wrong_instance_or_stale(self):
        for key, value in (
            ("instance", "f" * 32),
            ("observed_ns", 1),
            ("invocation", "f" * 32),
        ):
            receipt = copy.deepcopy(self.receipt)
            receipt[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                CORE["validate"](
                    receipt, self.expected, (self.start, time.monotonic_ns())
                )

    def test_concurrent_receive(self):
        receiver = self.receiver()
        self.send()
        outcomes = []

        def receive():
            try:
                receiver.receive()
                outcomes.append(True)
            except ValueError:
                outcomes.append(False)

        workers = [threading.Thread(target=receive) for _ in range(2)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(3)
            self.assertFalse(worker.is_alive())
        self.assertCountEqual(outcomes, [True, False])
