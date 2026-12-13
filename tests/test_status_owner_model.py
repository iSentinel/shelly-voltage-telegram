"""Synthetic exclusive owner checks; no network or production access."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import TestCase

from scripts.status_owner_model import OPERATIONS, Operation, StatusOwner


class StatusOwnerModelTests(TestCase):
    """Exercise ownership and failure handling independently of delivery."""

    def test_concurrent_paths_have_one_owner(self):
        owner = StatusOwner()
        kinds = sorted(OPERATIONS)
        barrier = Barrier(len(kinds))

        def claim(kind):
            barrier.wait(timeout=5)
            return owner.claim(kind)

        with ThreadPoolExecutor(max_workers=len(kinds)) as pool:
            claims = list(pool.map(claim, kinds))
        active = [claim for claim in claims if claim is not None]
        self.assertEqual(len(active), 1)
        self.assertTrue(owner.complete(active[0], True))
        self.assertIsNone(owner.snapshot().active)

    def test_stale_forged_and_foreign_claims_do_not_complete(self):
        owner = StatusOwner()
        old = owner.claim("periodic")
        foreign = StatusOwner().claim("periodic")
        self.assertFalse(owner.complete(foreign, True))
        self.assertFalse(owner.complete(Operation(1, "periodic"), True))
        self.assertTrue(owner.complete(old, False))
        new = owner.claim("event")
        self.assertFalse(owner.complete(old, True))
        self.assertEqual(owner.snapshot().active, new.sequence)
        self.assertTrue(owner.complete(new, True))

    def test_ambiguous_outcome_quarantines_all_paths(self):
        owner = StatusOwner()
        active = owner.claim("cleanup")
        self.assertTrue(owner.complete(active, None))
        self.assertEqual(owner.snapshot().uncertain, active.sequence)
        for kind in OPERATIONS:
            self.assertIsNone(owner.claim(kind))

    def test_close_retains_active_claim(self):
        owner = StatusOwner()
        active = owner.claim("recovery")
        owner.close()
        self.assertIsNone(owner.claim("command"))
        self.assertTrue(owner.complete(active, True))
        self.assertTrue(owner.snapshot().closed)
        self.assertIsNone(owner.claim("periodic"))

    def test_invalid_input_does_not_change_state(self):
        owner = StatusOwner()
        with self.assertRaises(ValueError):
            owner.claim("other")
        claim = owner.claim("command")
        with self.assertRaises(TypeError):
            owner.complete(claim, 1)
        self.assertEqual(owner.snapshot().active, claim.sequence)
        self.assertTrue(owner.complete(claim, False))
