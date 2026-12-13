"""Synthetic coordination checks with no Telegram or storage access."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import TestCase

from scripts.status_scheduler_model import (
    MAX_PAYLOAD,
    MAX_QUEUED,
    StatusScheduler,
)


class StatusSchedulerModelTests(TestCase):
    """Validate ordering, backpressure and exact settlement."""

    def test_ordered_work_precedes_latest_periodic(self):
        scheduler = StatusScheduler()
        for kind, payload in (
            ("periodic", b"old"),
            ("event", b"first"),
            ("recovery", b"second"),
            ("periodic", b"latest"),
        ):
            self.assertTrue(scheduler.offer(kind, payload))
        for expected in (b"first", b"second", b"latest"):
            work = scheduler.take()
            self.assertEqual(work.payload, expected)
            self.assertIsNone(scheduler.take())
            self.assertTrue(scheduler.complete(work, True))
        self.assertIsNone(scheduler.take())

    def test_ordered_rejection_retains_head_and_exact_claim(self):
        scheduler = StatusScheduler()
        scheduler.offer("event", b"one")
        scheduler.offer("event", b"two")
        first = scheduler.take()
        self.assertTrue(scheduler.complete(first, False))
        retry = scheduler.take()
        self.assertEqual(retry.payload, b"one")
        self.assertFalse(scheduler.complete(first, True))
        self.assertEqual(scheduler.queued_ordered(), 2)
        self.assertTrue(scheduler.complete(retry, True))
        self.assertEqual(scheduler.take().payload, b"two")

    def test_periodic_active_and_ordered_arrival(self):
        scheduler = StatusScheduler()
        scheduler.offer("periodic", b"old")
        active = scheduler.take()
        scheduler.offer("event", b"event")
        scheduler.offer("periodic", b"new")
        self.assertIsNone(scheduler.take())
        self.assertTrue(scheduler.complete(active, True))
        event = scheduler.take()
        self.assertEqual(event.payload, b"event")
        self.assertTrue(scheduler.complete(event, True))
        self.assertEqual(scheduler.take().payload, b"new")

    def test_ambiguous_retains_ordered_work(self):
        for kind in ("periodic", "event"):
            with self.subTest(kind=kind):
                scheduler = StatusScheduler()
                scheduler.offer(kind, b"active")
                active = scheduler.take()
                scheduler.offer("recovery", b"queued")
                self.assertTrue(scheduler.complete(active, None))
                self.assertEqual(
                    scheduler.queued_ordered(), 1 + (kind == "event")
                )
                self.assertFalse(scheduler.offer("event", b"later"))
                self.assertIsNone(scheduler.take())

    def test_bounded_backpressure(self):
        scheduler = StatusScheduler()
        for _ in range(MAX_QUEUED):
            self.assertTrue(scheduler.offer("event", b"x" * MAX_PAYLOAD))
        self.assertFalse(scheduler.offer("event", b"overflow"))
        active = scheduler.take()
        self.assertFalse(scheduler.offer("event", b"overflow"))
        self.assertTrue(scheduler.complete(active, True))
        self.assertTrue(scheduler.offer("event", b"new"))
        with self.assertRaises(ValueError):
            scheduler.offer("periodic", b"x" * (MAX_PAYLOAD + 1))

    def test_close_preserves_ordered_head_and_tail(self):
        scheduler = StatusScheduler()
        scheduler.offer("command", b"one")
        scheduler.offer("cleanup", b"two")
        active = scheduler.take()
        scheduler.close()
        self.assertFalse(scheduler.offer("event", b"late"))
        self.assertTrue(scheduler.complete(active, True))
        self.assertEqual(scheduler.queued_ordered(), 1)
        self.assertIsNone(scheduler.take())

    def test_concurrent_claimants(self):
        scheduler = StatusScheduler()
        scheduler.offer("event", b"one")
        gate = Barrier(4)

        def take():
            gate.wait(timeout=5)
            return scheduler.take()

        with ThreadPoolExecutor(max_workers=4) as pool:
            claims = list(pool.map(lambda _: take(), range(4)))
        self.assertEqual(sum(claim is not None for claim in claims), 1)
