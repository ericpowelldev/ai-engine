"""Tests of the worker tiers form."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.forms.worker_tiers import WORKER_TIERS, is_worker_tier, worker_tier_problem

# CORE - WORKER TIERS TESTS ---------------------------------------------------------------- #


class WorkerTiersTest(unittest.TestCase):
    def test_only_the_named_tiers_are_tiers(self) -> None:
        self.assertTrue(all(is_worker_tier(name) for name in WORKER_TIERS))
        self.assertFalse(is_worker_tier("middle"))
        self.assertFalse(is_worker_tier(None))
        self.assertIsNone(worker_tier_problem(WORKER_TIERS[0]))
        self.assertIn("middle", worker_tier_problem("middle"))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
