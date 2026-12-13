"""Offline scheduling contracts for future periodic delivery separation."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from unittest import TestCase

from scripts.periodic_delivery_model import PeriodicMailbox


class PeriodicDeliveryModelTests(TestCase):
    """Validate the bounded mailbox without real publication or I/O."""

    def test_latest_pending_frame_replaces_older_periodic_frame(self):
        box = PeriodicMailbox()
        self.assertEqual(box.offer(b"one"), 1)
        self.assertEqual(box.offer(b"two"), 2)
        self.assertEqual(box.snapshot().coalesced, 1)
        frame = box.take()
        self.assertEqual((frame.sequence, frame.payload), (2, b"two"))
        self.assertIsNone(box.take())
        self.assertTrue(box.complete(2, True))
        self.assertEqual(box.snapshot().acknowledged, 2)

    def test_in_flight_delivery_does_not_block_new_offers(self):
        box = PeriodicMailbox()
        box.offer(b"first")
        entered, release = Event(), Event()

        def deliver():
            frame = box.take()
            entered.set()
            if not release.wait(5):
                raise TimeoutError("fixture delivery")
            return box.complete(frame.sequence, True)

        with ThreadPoolExecutor(max_workers=2) as pool:
            worker = pool.submit(deliver)
            try:
                self.assertTrue(entered.wait(5))
                self.assertEqual(pool.submit(box.offer, b"next").result(2), 2)
                self.assertEqual(box.offer(b"latest"), 3)
                self.assertIsNone(box.take())
                state = box.snapshot()
                self.assertEqual((state.in_flight, state.pending), (1, 3))
                self.assertIsNone(state.acknowledged)
            finally:
                release.set()
            self.assertTrue(worker.result(5))
        self.assertEqual(box.snapshot().acknowledged, 1)
        self.assertEqual(box.take().sequence, 3)

    def test_concurrent_claimants_cannot_duplicate_work(self):
        box = PeriodicMailbox()
        box.offer(b"one")
        barrier = Barrier(4)

        def claim():
            barrier.wait(timeout=5)
            return box.take()

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: claim(), range(4)))
        claimed = [item for item in results if item is not None]
        self.assertEqual(len(claimed), 1)
        self.assertEqual(claimed[0].sequence, 1)

    def test_failure_does_not_acknowledge_or_replay_frame(self):
        box = PeriodicMailbox()
        box.offer(b"one")
        box.take()
        self.assertTrue(box.complete(1, True))
        box.offer(b"two")
        box.take()
        self.assertTrue(box.complete(2, False))
        self.assertEqual(box.snapshot().acknowledged, 1)
        self.assertIsNone(box.take())
        self.assertFalse(box.complete(2, True))

    def test_uncertain_delivery_blocks_all_subsequent_work(self):
        box = PeriodicMailbox()
        box.offer(b"confirmed")
        box.take()
        box.complete(1, True)
        box.offer(b"uncertain")
        box.take()
        box.offer(b"newer")
        self.assertTrue(box.complete(2, None))
        state = box.snapshot()
        self.assertEqual(state.acknowledged, 1)
        self.assertEqual(state.uncertain, 2)
        self.assertIsNone(state.pending)
        self.assertIsNone(box.take())
        self.assertIsNone(box.offer(b"another"))
        self.assertFalse(box.complete(2, True))
        self.assertEqual(box.snapshot().uncertain, 2)

    def test_stale_and_duplicate_completions_leave_current_claim_intact(self):
        box = PeriodicMailbox()
        box.offer(b"one")
        box.take()
        box.complete(1, True)
        box.offer(b"two")
        box.take()
        self.assertFalse(box.complete(1, True))
        self.assertFalse(box.complete(3, True))
        self.assertEqual(box.snapshot().in_flight, 2)
        self.assertTrue(box.complete(2, True))
        self.assertFalse(box.complete(2, False))
        self.assertEqual(box.snapshot().acknowledged, 2)

    def test_close_drops_pending_and_preserves_outstanding_result(self):
        box = PeriodicMailbox()
        box.offer(b"one")
        box.take()
        box.offer(b"two")
        box.close()
        box.close()
        self.assertTrue(box.snapshot().closed)
        self.assertIsNone(box.snapshot().pending)
        self.assertIsNone(box.offer(b"three"))
        self.assertIsNone(box.take())
        self.assertTrue(box.complete(1, True))
        self.assertEqual(box.snapshot().acknowledged, 1)

    def test_mutable_payload_and_invalid_result_are_rejected(self):
        box = PeriodicMailbox()
        with self.assertRaises(TypeError):
            box.offer(bytearray(b"mutable"))
        self.assertEqual(box.offer(b"immutable"), 1)
        box.take()
        with self.assertRaises(TypeError):
            box.complete(True, True)
        with self.assertRaises(TypeError):
            box.complete(1, 1)
        self.assertEqual(box.snapshot().in_flight, 1)

    def test_queue_bound_holds_through_large_burst(self):
        box = PeriodicMailbox()
        box.offer(b"active")
        box.take()
        for number in range(2, 10002):
            box.offer(str(number).encode())
        state = box.snapshot()
        self.assertEqual((state.in_flight, state.pending), (1, 10001))
        self.assertEqual(state.coalesced, 9999)
        self.assertTrue(box.complete(1, True))
        self.assertEqual(box.take().payload, b"10001")

    def test_virtual_slow_delivery_preserves_sampling_schedule(self):
        """Use virtual time to prove bounded periodic backlog."""
        box = PeriodicMailbox()
        active = None
        finish = None
        samples = []
        confirmed = []
        for tick in range(121):
            if finish == tick:
                self.assertTrue(box.complete(active.sequence, True))
                confirmed.append(active.sequence)
                active, finish = None, None
            if tick % 10 == 0:
                samples.append(tick)
                self.assertIsNotNone(box.offer(str(tick).encode()))
            if active is None:
                active = box.take()
                if active is not None:
                    finish = tick + 30
            state = box.snapshot()
            self.assertLessEqual(
                int(state.pending is not None)
                + int(state.in_flight is not None),
                2,
            )
        self.assertEqual(samples, list(range(0, 121, 10)))
        self.assertEqual(confirmed, [1, 4, 7, 10])
        self.assertEqual(box.snapshot().coalesced, 8)
        self.assertEqual(box.snapshot().in_flight, 13)
