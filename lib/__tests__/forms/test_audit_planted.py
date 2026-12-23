"""Tests of the form of an audit's planted pieces and of reading a module's planted file."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lib.forms.audit_planted import AUDIT_PLANTED_FILE, planted_of, read_planted

# CONSTANTS ---------------------------------------------------------------- #

PAIR = {"item": "one-label", "path": "docs/jars.md", "breaks": "The jar has two labels.", "keeps": "The jar has one label."}

# CORE - AUDIT PLANTED TESTS ---------------------------------------------------------------- #


class AuditPlantedTest(unittest.TestCase):
    def test_pairs_in_the_form_are_kept_with_only_their_fields(self) -> None:
        self.assertEqual(planted_of([{**PAIR, "extra": 1}, PAIR]), ([PAIR, PAIR], []))

    def test_a_pair_out_of_the_form_is_a_problem(self) -> None:
        wrong = [
            *({key: value for key, value in PAIR.items() if key != missing} for missing in PAIR),
            {**PAIR, "keeps": " "},
            {**PAIR, "keeps": f"{PAIR['breaks']}\n"},
            {**PAIR, "path": "../jars.md"},
            "text",
        ]
        found, problems = planted_of(wrong)
        self.assertEqual(found, [])
        self.assertEqual(len(problems), len(wrong))
        self.assertEqual(len(planted_of(PAIR)[1]), 1)

    def test_a_piece_may_say_its_places_which_stay_inside_and_run_on(self) -> None:
        line, text = "--- docs/lids.md, lines 3 to 4 ---\n", "The lid is red.\n"
        for breaks, is_right in (
            (line + text, True),
            (f"{line}{text}\n--- docs/jars.md, lines 1 to 1 ---\n{text}", True),
            (f"{text}{line}", True),
            (line, False),
            (f"{line}{text}{line}", False),
            (line.replace("docs/", "../") + text, False),
            (line.replace("3 to 4", "4 to 3") + text, False),
            (line.replace("3 to 4", "0 to 4") + text, False),
        ):
            with self.subTest(breaks=breaks):
                self.assertEqual(len(planted_of([{**PAIR, "breaks": breaks}])[1]), int(not is_right))

    def test_a_module_s_planted_file_is_read_and_a_missing_one_gives_none(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / AUDIT_PLANTED_FILE
            self.assertEqual(read_planted(Path(folder)), ([], []))
            path.parent.mkdir()
            path.write_text("{", encoding="utf-8")
            self.assertEqual(len(read_planted(Path(folder))[1]), 1)
            path.write_text(json.dumps([PAIR]), encoding="utf-8")
            self.assertEqual(read_planted(Path(folder)), ([PAIR], []))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
