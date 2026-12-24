"""Tests of the limits' checks: the headroom of a limit, and each check over a settings file and a fixture transcript reader in a temporary folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest
from pathlib import Path

from lib.files.python_file import load_python_file
from lib.options.headroom import with_headroom
from lib.sessions.folders import find_session_folder

kit = load_python_file(Path(__file__).resolve().parent / "limits_test_case.py", once=True)

CHECKS = kit.CHECKS
READING = kit.READING
LARGEST = kit.LARGEST
MODULE_KEY = kit.MODULE_KEY
SESSION_ID = kit.SESSION_ID
SMALLEST = kit.SMALLEST
WORKER_ID = kit.WORKER_ID

# CORE - TESTS ---------------------------------------------------------------- #


class HeadroomTest(unittest.TestCase):
    def test_the_soft_token_limit_and_the_turn_limit_lose_their_headroom_and_the_step_keeps_its_size(self) -> None:
        limits = {"soft_tokens": 1000, "token_step": 500, "turns": 20}
        lowered = CHECKS.limits_with_headroom(limits, 10)
        self.assertEqual(lowered, {"soft_tokens": with_headroom(1000, 10), "token_step": 500, "turns": with_headroom(20, 10)})

    def test_a_limit_above_zero_stays_at_least_one_and_a_limit_of_zero_stays_none(self) -> None:
        self.assertEqual(CHECKS.limits_with_headroom({"soft_tokens": 1, "token_step": 1, "turns": 1}, 10)["turns"], 1)
        self.assertEqual(CHECKS.limits_with_headroom({"soft_tokens": 1, "token_step": 1, "turns": 0}, 10)["turns"], 0)


class ChecksTest(kit.LimitsTestCase):
    def test_the_guard_blocks_a_worker_and_passes_the_main_agent(self) -> None:
        self.assertTrue(CHECKS.check_guard(self.worker_call()).block)
        self.assertIsNone(CHECKS.check_guard(self.worker_call(worker_id="")))

    def test_a_brief_is_judged_only_when_the_main_agent_starts_the_worker(self) -> None:
        self.write_settings(brief_limit=5, reader=None)
        verdict = CHECKS.check_brief(READING.WorkerLaunch("", f"worker-{SMALLEST}", "Label the jars."), self.wired, MODULE_KEY)
        self.assertEqual((verdict.block, len(verdict.text.splitlines())), (False, 2))
        self.assertIsNone(CHECKS.check_brief(READING.WorkerLaunch(WORKER_ID, f"worker-{SMALLEST}", "Label the jars."), self.wired, MODULE_KEY))

    def test_a_brief_is_not_judged_without_a_settings_file(self) -> None:
        self.assertIsNone(CHECKS.check_brief(READING.WorkerLaunch("", f"worker-{SMALLEST}", "Label the jars."), self.wired, MODULE_KEY))

    def test_the_soft_token_limit_notes_a_step_once_and_keeps_it_in_the_sessions_folder(self) -> None:
        self.write_settings(soft_tokens=100, token_step=50)
        self.write_worker_transcript([20, 120])
        verdict = CHECKS.check_limits(self.worker_call(finished=True), self.wired, MODULE_KEY)
        self.assertFalse(verdict.block)
        self.assertIn("120", verdict.text)
        self.assertIsNone(CHECKS.check_limits(self.worker_call(finished=True), self.wired, MODULE_KEY))
        self.assertTrue(READING.marker_in(find_session_folder(self.sessions, SESSION_ID), WORKER_ID).is_file())

    def test_no_token_note_is_ever_given_with_soft_tokens_at_zero(self) -> None:
        self.write_settings(soft_tokens=0, token_step=1, turns=0)
        self.write_worker_transcript([1_000_000])
        self.assertIsNone(CHECKS.check_limits(self.worker_call(finished=True), self.wired, MODULE_KEY))
        self.assertIsNone(find_session_folder(self.sessions, SESSION_ID))

    def test_the_turn_limit_of_the_workers_tier_blocks(self) -> None:
        self.write_settings(turns=0, own_tiers={SMALLEST: {"turns": 2}})
        self.write_worker_transcript([1, 2])
        self.assertTrue(CHECKS.check_limits(self.worker_call(), self.wired, MODULE_KEY).block)
        self.assertIsNone(CHECKS.check_limits(self.worker_call(worker_type=f"worker-{LARGEST}"), self.wired, MODULE_KEY))

    def test_the_soft_token_limit_notes_from_the_limit_less_its_headroom(self) -> None:
        self.write_settings(soft_tokens=1000, token_step=500, headroom_percent=10)
        lowered = with_headroom(1000, 10)
        self.write_worker_transcript([lowered - 1])
        self.assertIsNone(CHECKS.check_limits(self.worker_call(finished=True), self.wired, MODULE_KEY))
        self.assertIsNone(find_session_folder(self.sessions, SESSION_ID))
        self.write_worker_transcript([lowered - 1, lowered])
        self.assertFalse(CHECKS.check_limits(self.worker_call(finished=True), self.wired, MODULE_KEY).block)

    def test_the_turn_limit_blocks_from_the_limit_less_its_headroom(self) -> None:
        self.write_settings(turns=20, headroom_percent=10)
        lowered = with_headroom(20, 10)
        self.write_worker_transcript(list(range(lowered - 1)))
        self.assertIsNone(CHECKS.check_limits(self.worker_call(), self.wired, MODULE_KEY))
        self.write_worker_transcript(list(range(lowered)))
        self.assertTrue(CHECKS.check_limits(self.worker_call(), self.wired, MODULE_KEY).block)

    def test_each_limit_acts_on_its_own_side_of_the_call(self) -> None:
        self.write_settings(soft_tokens=100, token_step=50, turns=1)
        self.write_worker_transcript([120])
        self.assertTrue(CHECKS.check_limits(self.worker_call(), self.wired, MODULE_KEY).block)
        self.assertIsNone(find_session_folder(self.sessions, SESSION_ID))
        note = CHECKS.check_limits(self.worker_call(finished=True), self.wired, MODULE_KEY)
        self.assertFalse(note.block)
        self.assertIn("120", note.text)

    def test_a_missing_settings_file_transcript_or_unsafe_identifier_passes(self) -> None:
        self.write_worker_transcript([500])
        self.assertIsNone(CHECKS.check_limits(self.worker_call(), self.wired, MODULE_KEY))
        self.write_settings(turns=1)
        self.assertIsNone(CHECKS.check_limits(self.worker_call(worker_id="../w1"), self.wired, MODULE_KEY))
        self.assertIsNone(CHECKS.check_limits(self.worker_call(worker_id="w2"), self.wired, MODULE_KEY))
        self.assertIsNone(CHECKS.check_limits(self.worker_call(worker_id=""), self.wired, MODULE_KEY))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
