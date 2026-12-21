"""Tests of the neutral limits: the checks of the options, the limits of each tier, the tier of a worker, the steps of the soft token limit, the turn limit, the guard, and each check over a settings file and a fixture transcript reader in a temporary folder."""

# IMPORTS ---------------------------------------------------------------- #

import importlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from lib.forms.worker_tiers import WORKER_TIERS

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
LIMITS_FOLDER = MODULE_FOLDER / "utils" / "limits"
FIXTURE_READER = MODULE_FOLDER / "__fixtures__" / "utils" / "limits" / "list_reader.py"
DEFAULT_OPTIONS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]
SMALLEST, LARGEST = WORKER_TIERS[0], WORKER_TIERS[-1]
SESSION_ID = "session-1"
WORKER_ID = "w1"
ENTRY_NAME = "limits-entry"

# HELPERS ---------------------------------------------------------------- #


def limits_file(name: str):
    """Import a file of the limits as the scripts do, with its folder first on the import path and no bytecode written."""
    if str(LIMITS_FOLDER) not in sys.path:
        sys.path.insert(0, str(LIMITS_FOLDER))
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        return importlib.import_module(name)
    finally:
        sys.dont_write_bytecode = writes_bytecode


def options_with(**changes) -> dict:
    """Give the default options with some changed."""
    return {**json.loads(json.dumps(DEFAULT_OPTIONS)), **changes}


# VARIABLES ---------------------------------------------------------------- #

SETTINGS = limits_file("limit_settings")
RULES = limits_file("limit_rules")
READING = limits_file("worker_reading")
CHECKS = limits_file("limit_checks")

# CORE - TESTS ---------------------------------------------------------------- #


class OptionsTest(unittest.TestCase):
    def test_the_default_options_can_be_used(self) -> None:
        self.assertEqual(SETTINGS.options_problems(DEFAULT_OPTIONS), [])

    def test_each_unusable_option_is_one_problem(self) -> None:
        cases = [
            {"guard": "yes"},
            {"turn_limit": -1},
            {"soft_token_limit": 0},
            {"soft_token_step": True},
            {"tier_limits": []},
            {"tier_limits": {"huge": {"turn_limit": 5}}},
            {"tier_limits": {SMALLEST: {"turns": 5}}},
            {"tier_limits": {SMALLEST: {"turn_limit": 1.5}}},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                self.assertEqual(len(SETTINGS.options_problems(options_with(**changes))), 1)

    def test_a_tiers_own_limits_lay_over_the_general_ones(self) -> None:
        options = options_with(tier_limits={SMALLEST: {"turn_limit": DEFAULT_OPTIONS["turn_limit"] + 1}})
        limits = SETTINGS.limits_by_tier(options)
        self.assertEqual(set(limits), set(WORKER_TIERS))
        self.assertEqual(limits[SMALLEST]["turn_limit"], DEFAULT_OPTIONS["turn_limit"] + 1)
        self.assertEqual(limits[SMALLEST]["soft_token_limit"], DEFAULT_OPTIONS["soft_token_limit"])
        self.assertEqual(limits[LARGEST]["turn_limit"], DEFAULT_OPTIONS["turn_limit"])

    def test_a_turn_limit_is_wired_while_any_tier_has_one(self) -> None:
        self.assertFalse(SETTINGS.has_turn_limit(options_with(turn_limit=0)))
        self.assertTrue(SETTINGS.has_turn_limit(options_with(turn_limit=0, tier_limits={LARGEST: {"turn_limit": 3}})))


class RulesTest(unittest.TestCase):
    def test_a_type_names_its_tier_as_its_last_part_and_any_other_counts_as_the_largest(self) -> None:
        self.assertEqual(RULES.tier_of_worker(f"worker-{SMALLEST}"), SMALLEST)
        for worker_type in ("Explore", "", SMALLEST, "worker-huge"):
            self.assertEqual(RULES.tier_of_worker(worker_type), LARGEST)

    def test_each_step_of_the_soft_token_limit_is_noted_once(self) -> None:
        limits = {"soft_token_limit": 100, "soft_token_step": 50, "turn_limit": 0}
        self.assertEqual(RULES.token_verdict(99, limits, 0), (None, 0))
        verdict, step = RULES.token_verdict(100, limits, 0)
        self.assertEqual((verdict.block, step), (False, 1))
        self.assertEqual(RULES.token_verdict(149, limits, step), (None, step))
        self.assertEqual(RULES.token_verdict(260, limits, step)[1], 4)

    def test_the_turn_limit_blocks_from_its_count_and_zero_means_none(self) -> None:
        limits = {"soft_token_limit": 1, "soft_token_step": 1, "turn_limit": 3}
        self.assertIsNone(RULES.turn_verdict(2, limits))
        self.assertTrue(RULES.turn_verdict(3, limits).block)
        self.assertIsNone(RULES.turn_verdict(500, dict(limits, turn_limit=0)))


class ChecksTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.wired = self.root / "wired"
        self.state = self.root / "state"
        self.transcript = self.root / "transcripts" / f"{SESSION_ID}.jsonl"

    def write_settings(self, **changes) -> None:
        """Write the settings file of the temporary wired folder from the default options with some changed."""
        path = self.wired / SETTINGS.settings_path(ENTRY_NAME)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(SETTINGS.render_limit_settings(options_with(**changes), str(self.state), str(FIXTURE_READER)), encoding="utf-8")

    def write_worker_transcript(self, contexts) -> None:
        """Write the worker's transcript in the fixture reader's form."""
        path = self.transcript.with_suffix("") / f"{WORKER_ID}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(contexts), encoding="utf-8")

    def worker_call(self, worker_id: str = WORKER_ID, worker_type: str = f"worker-{SMALLEST}"):
        """Give a call of a tool by a worker of the session."""
        return READING.WorkerCall(SESSION_ID, worker_id, worker_type, str(self.transcript))

    def test_the_guard_blocks_a_worker_and_passes_the_main_agent(self) -> None:
        self.assertTrue(CHECKS.check_guard(self.worker_call()).block)
        self.assertIsNone(CHECKS.check_guard(self.worker_call(worker_id="")))

    def test_the_soft_token_limit_notes_a_step_once_and_keeps_it_in_the_sessions_folder(self) -> None:
        self.write_settings(soft_token_limit=100, soft_token_step=50)
        self.write_worker_transcript([20, 120])
        verdict = CHECKS.check_soft_token_limit(self.worker_call(), self.wired, ENTRY_NAME)
        self.assertFalse(verdict.block)
        self.assertIn("120", verdict.text)
        self.assertIsNone(CHECKS.check_soft_token_limit(self.worker_call(), self.wired, ENTRY_NAME))
        self.assertTrue((self.state / SESSION_ID / READING.STATE_SUBFOLDER / f"{WORKER_ID}{READING.MARKER_SUFFIX}").is_file())

    def test_the_turn_limit_of_the_workers_tier_blocks(self) -> None:
        self.write_settings(turn_limit=0, tier_limits={SMALLEST: {"turn_limit": 2}})
        self.write_worker_transcript([1, 2])
        self.assertTrue(CHECKS.check_turn_limit(self.worker_call(), self.wired, ENTRY_NAME).block)
        self.assertIsNone(CHECKS.check_turn_limit(self.worker_call(worker_type=f"worker-{LARGEST}"), self.wired, ENTRY_NAME))

    def test_a_missing_settings_file_transcript_or_unsafe_identifier_passes(self) -> None:
        self.write_worker_transcript([500])
        self.assertIsNone(CHECKS.check_turn_limit(self.worker_call(), self.wired, ENTRY_NAME))
        self.write_settings(turn_limit=1)
        self.assertIsNone(CHECKS.check_turn_limit(self.worker_call(worker_id="../w1"), self.wired, ENTRY_NAME))
        self.assertIsNone(CHECKS.check_turn_limit(self.worker_call(worker_id="w2"), self.wired, ENTRY_NAME))
        self.assertIsNone(CHECKS.check_soft_token_limit(self.worker_call(worker_id=""), self.wired, ENTRY_NAME))


if __name__ == "__main__":
    unittest.main()
