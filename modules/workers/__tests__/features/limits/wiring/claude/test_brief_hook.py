"""Tests of the brief hook for Claude: which launch of a subagent it judges, and what it reads of the event."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import io
import json
import unittest
from pathlib import Path

from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parents[2] / "limits_test_case.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

WIRING = "wiring/claude/"
BRIEF_HOOK = kit.limits_file(f"{WIRING}brief_hook")
HOOK_ANSWER = kit.limits_file(f"{WIRING}hook_answer")
TIER_WORKER = f"worker-{kit.SMALLEST}"

# HELPERS ---------------------------------------------------------------- #


def launch_event(worker_type: str = TIER_WORKER, **fields) -> dict:
    """Give the event after a launch whose brief lacks its parts."""
    return {"hook_event_name": HOOK_ANSWER.TOOL_RAN_EVENT, "tool_input": {"subagent_type": worker_type, "prompt": "Label the jars."}, **fields}


# CORE - TESTS ---------------------------------------------------------------- #


class BriefHookTest(kit.LimitsTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.write_settings()

    def answer(self, text: str) -> str:
        """Give what the hook prints for its input."""
        printed = io.StringIO()
        HOOK_ANSWER.run_hook(HOOK_ANSWER.worker_launch_of, lambda launch: BRIEF_HOOK.check_tier_brief(launch, self.wired, kit.MODULE_KEY), io.StringIO(text), printed)
        return printed.getvalue()

    def test_a_launch_of_a_tiers_worker_is_noted_beside_its_result(self) -> None:
        output = json.loads(self.answer(json.dumps(launch_event())))["hookSpecificOutput"]
        self.assertEqual(set(output), {"hookEventName", "additionalContext"})
        self.assertEqual(output["hookEventName"], HOOK_ANSWER.TOOL_RAN_EVENT)
        self.assertIn(f"`{TIER_WORKER}`", output["additionalContext"])

    def test_the_explorer_another_subagent_and_a_launch_by_a_subagent_are_not_judged(self) -> None:
        others = [launch_event(name) for name in ("Explore", "general-purpose", f"baker-{kit.SMALLEST}", "worker-huge", "")]
        for event in (*others, launch_event(agent_id=kit.WORKER_ID)):
            with self.subTest(event=event):
                self.assertEqual(self.answer(json.dumps(event)), "")

    def test_an_input_that_cannot_be_read_prints_nothing(self) -> None:
        for text in ("", "not JSON", json.dumps({"tool_input": "Label the jars."})):
            with self.subTest(text=text):
                self.assertEqual(self.answer(text), "")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
