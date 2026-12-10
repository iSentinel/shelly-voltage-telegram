"""Strict transport evidence, no network or production credentials."""

import copy
import hashlib
import json
import runpy
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
CORE = runpy.run_path(str(HERE / "scripts/supervised-receipt-collector-qa.py"))
NATIVE = runpy.run_path(str(HERE / "scripts/supervised-native-evidence-qa.py"))


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.key = b"k" * 32
        self.target = (1807, "-100123")
        self.invocation = "a" * 32
        self.media = CORE["PNG"] + b"synthetic"
        self.data = dict(
            chat_id=self.target[1],
            message_id="1807",
            media=json.dumps(
                dict(type="photo", media="attach://photo", caption="QA")
            ),
        )
        self.payload = dict(
            ok=True,
            result=dict(
                message_id=1807,
                chat={"id": -100123},
                photo=[{"file_id": "private-fixture"}],
                caption="QA",
            ),
        )

    def collect(self, status=200, method="editMessageMedia"):
        return CORE["collect"](
            self.key,
            self.target,
            self.invocation,
            (method, self.data, self.media),
            (status, self.payload),
            100,
        )

    def test_exact_receipt(self):
        receipt = self.collect()
        self.assertEqual(
            receipt["media_sha256"], hashlib.sha256(self.media).hexdigest()
        )
        binding = dict(
            message_id=1807,
            chat_binding=CORE["chat_binding"](self.key, self.target[1]),
        )
        NATIVE["validate_delivery"](
            receipt, binding, self.invocation, (99, 101)
        )
        self.assertNotIn(self.target[1], repr(receipt))
        self.assertNotIn("private-fixture", repr(receipt))

    def test_http_error_even_if_json_ok(self):
        with self.assertRaises(ValueError):
            self.collect(500)

    def test_wrong_method(self):
        with self.assertRaises(ValueError):
            self.collect(method="sendPhoto")

    def test_wrong_request(self):
        self.data["message_id"] = "1819"
        with self.assertRaises(ValueError):
            self.collect()

    def test_wrong_result(self):
        original = copy.deepcopy(self.payload)
        for field, value in (
            ("message_id", 1819),
            ("chat", {"id": -100999}),
            ("caption", "foreign"),
            ("photo", []),
        ):
            self.payload = copy.deepcopy(original)
            self.payload["result"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.collect()

    def test_no_op_or_nonboolean(self):
        for value in (False, 1, "true"):
            self.payload["ok"] = value
            with self.assertRaises(ValueError):
                self.collect()

    def test_invalid_media(self):
        self.media = b"not png"
        with self.assertRaises(ValueError):
            self.collect()

    def test_binding_is_keyed(self):
        self.assertNotEqual(
            CORE["chat_binding"](self.key, self.target[1]),
            CORE["chat_binding"](b"z" * 32, self.target[1]),
        )
