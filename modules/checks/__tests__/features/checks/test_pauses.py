"""Tests of the pauses of a session: which second try is the same action, and what happens where no pause can be recorded."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path

from lib.files.python_file import load_python_file

kit = load_python_file(Path(__file__).resolve().parent / "checks_test_case.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

PAUSING = kit.declared("finds.py", on_finding="pauses")

# VARIABLES ---------------------------------------------------------------- #

OUTCOMES = kit.checks_file("outcomes")
PAUSES = kit.checks_file("pauses")
Action = kit.checks_file("action").Action

# HELPERS ---------------------------------------------------------------- #


def write_of(text, **given):
    """Build the action that writes a label with a text, or None for a text that is not known."""
    fields = {"file": "/work/label.txt", "session_id": kit.SESSION_ID, "fact_sources": {"new_text": lambda: text}, **given}
    return Action(**fields)


# CORE - TESTS ---------------------------------------------------------------- #


class PausesTest(kit.ChecksTestCase):
    def test_the_same_write_is_stopped_once_whatever_the_message_of_the_second_try(self) -> None:
        check = kit.declared("show_env.py", on_finding="pauses")
        [first] = self.run_all([check], write_of("tomato"), {"SHOW": "NOTE", "NOTE": "one"})
        self.assertTrue(OUTCOMES.stops_action(check, first))
        self.assertEqual(self.kinds([check], write_of("tomato"), {"SHOW": "NOTE", "NOTE": "two"}), ["pass"])

    def test_another_agent_a_changed_text_another_file_and_another_check_are_stopped_again(self) -> None:
        self.assertEqual(self.kinds([PAUSING], write_of("tomato")), ["finding"])
        for action in (write_of("tomato", worker_id="w1"), write_of("tomato 2026"), write_of("tomato", file="/work/other.txt")):
            self.assertEqual(self.kinds([PAUSING], action), ["finding"])
        self.assertEqual(self.kinds([{**PAUSING, "name": "label-other"}, PAUSING], write_of("tomato")), ["finding", "pass"])

    def test_the_same_command_is_stopped_once(self) -> None:
        for command, kind in (("ls labels", "finding"), ("ls labels", "pass"), ("ls", "finding")):
            self.assertEqual(self.kinds([PAUSING], Action(command=command, session_id=kit.SESSION_ID)), [kind])

    def test_a_write_whose_text_is_not_known_is_known_by_the_agents_own_input(self) -> None:
        for raw_input, kind in (("cell one", "finding"), ("cell one", "pass"), ("cell two", "finding")):
            self.assertEqual(self.kinds([PAUSING], write_of(None, raw_input=raw_input)), [kind])

    def test_a_pause_is_recorded_also_when_a_block_stops_the_same_action(self) -> None:
        checks = [PAUSING, kit.declared("finds.py", name="label-block")]
        self.assertEqual(self.kinds(checks, write_of("tomato")), ["finding", "finding"])
        self.assertEqual(self.kinds(checks, write_of("tomato")), ["pass", "finding"])

    def test_without_a_session_or_a_folder_that_can_be_written_the_check_warns_each_time(self) -> None:
        blocked = self.blocked_path()
        cases = ({"action": write_of("tomato", session_id="")}, {"action": write_of("tomato"), "sessions_folder": str(blocked)}, {"action": write_of("tomato"), "sessions_folder": ""})
        for case in cases:
            for _try in range(2):
                [outcome] = self.run_all([PAUSING], **case)
                self.assertEqual((outcome.kind, bool(outcome.message)), ("warning", True))
                self.assertFalse(OUTCOMES.stops_action(PAUSING, outcome))

    def test_a_record_that_cannot_be_made_in_the_sessions_folder_is_a_warning(self) -> None:
        blocked = self.blocked_path()
        found = OUTCOMES.Outcome("finding", "Mind the label.")
        self.assertEqual(PAUSES.settled_pause(found, blocked / "record"), OUTCOMES.Outcome("warning", "Mind the label."))

    def test_a_failure_of_a_check_that_pauses_is_no_pause(self) -> None:
        self.assertEqual(self.kinds([kit.declared("crashes.py", on_finding="pauses")], write_of("tomato")), ["failed"])
        self.assertFalse(self.sessions.exists())


if __name__ == "__main__":
    unittest.main()
