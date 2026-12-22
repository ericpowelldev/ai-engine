"""Tests of the `when` and `amendable` markers of a text."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from lib.documents.markers import amendable_parts, map_texts, read_markers, remove_amendable, replace_amendable, resolve_when

# CONSTANTS ---------------------------------------------------------------- #

STYLED_TEXT = (
    "Intro\n"
    "<!-- when: style=plain -->\n"
    "Plain labels.\n"
    "<!-- /when -->\n"
    "<!-- when: style=swap -->\n"
    "Swap labels.\n"
    "<!-- /when -->\n"
    "Outro\n"
)
AMENDABLE_TEXT = "Start.\n<!-- amendable: Records -->\nOriginal records.\n<!-- /amendable -->\nEnd.\n"

# CORE - READING ---------------------------------------------------------------- #


class ReadMarkersTest(unittest.TestCase):
    def test_broken_structures_are_problems(self) -> None:
        cases = {
            "<!-- /when -->": "closes nothing",
            "<!-- when: a=1 -->\nx": "never closed",
            "<!-- amendable: A -->\n<!-- when: a=1 -->\n<!-- /when -->\n<!-- /amendable -->": "sits inside",
            "<!-- when: nothing -->": "malformed",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                markers, problem = read_markers(text)
                self.assertEqual(markers, [])
                self.assertIn(expected, problem)

    def test_an_amendable_part_may_sit_inside_a_when_stretch(self) -> None:
        markers, problem = read_markers("<!-- when: a=1 -->\n<!-- amendable: A -->\nx\n<!-- /amendable -->\n<!-- /when -->\n")
        self.assertEqual(problem, "")
        self.assertEqual([marker.kind for marker in markers], ["when", "amendable", "/amendable", "/when"])

    def test_a_marker_inside_a_code_fence_is_literal_text(self) -> None:
        markers, problem = read_markers("```\n<!-- /when -->\n```\n")
        self.assertEqual((markers, problem), ([], ""))

    def test_amendable_parts_give_the_text_between_their_markers(self) -> None:
        parts, problem = amendable_parts(AMENDABLE_TEXT)
        self.assertEqual(problem, "")
        self.assertEqual([part.name for part in parts], ["Records"])
        self.assertEqual(AMENDABLE_TEXT[parts[0].text_start : parts[0].text_end], "Original records.\n")

    def test_map_texts_reaches_every_text_at_any_depth(self) -> None:
        value = {"a": "x", "b": ["y", {"c": "z"}, 3]}
        self.assertEqual(map_texts(value, str.upper), {"a": "X", "b": ["Y", {"c": "Z"}, 3]})


# CORE - CHANGING ---------------------------------------------------------------- #


class ResolveWhenTest(unittest.TestCase):
    def test_the_stretch_whose_option_matches_stays_without_its_markers(self) -> None:
        self.assertEqual(resolve_when(STYLED_TEXT, {"style": "swap"}), ("Intro\nSwap labels.\nOutro\n", []))

    def test_an_option_that_is_not_text_is_compared_in_json_s_form(self) -> None:
        text, problems = resolve_when("<!-- when: on=true -->\nYes.\n<!-- /when -->\n", {"on": True})
        self.assertEqual((text, problems), ("Yes.\n", []))

    def test_a_dotted_name_reads_an_option_inside_a_group(self) -> None:
        text = "<!-- when: labels.style=swap -->\nSwap labels.\n<!-- /when -->\n"
        self.assertEqual(resolve_when(text, {"labels": {"style": "swap"}}), ("Swap labels.\n", []))
        for options in ({"labels": {}}, {"labels": "swap"}, {"labels.style": "swap"}):
            with self.subTest(options=options):
                kept, problems = resolve_when(text, options)
                self.assertEqual((kept, len(problems)), ("", 1))

    def test_a_stretch_whose_option_is_not_set_is_dropped_and_reported(self) -> None:
        text, problems = resolve_when(STYLED_TEXT, {})
        self.assertEqual(text, "Intro\nOutro\n")
        self.assertEqual(len(problems), 2)
        self.assertIn("style", problems[0])

    def test_a_broken_text_stays_unchanged(self) -> None:
        self.assertEqual(resolve_when("<!-- /when -->", {})[0], "<!-- /when -->")


class AmendableTest(unittest.TestCase):
    def test_removing_keeps_the_text_between_the_markers(self) -> None:
        self.assertEqual(remove_amendable(AMENDABLE_TEXT), ("Start.\nOriginal records.\nEnd.\n", []))

    def test_an_inline_marker_is_cut_alone(self) -> None:
        self.assertEqual(remove_amendable("a <!-- amendable: X -->b<!-- /amendable --> c")[0], "a b c")

    def test_replacing_writes_the_new_text_between_the_markers_that_stay(self) -> None:
        text, found = replace_amendable(AMENDABLE_TEXT, "Records", "New records.")
        self.assertTrue(found)
        self.assertEqual(text, "Start.\n<!-- amendable: Records -->\nNew records.\n<!-- /amendable -->\nEnd.\n")
        self.assertEqual(remove_amendable(text)[0], "Start.\nNew records.\nEnd.\n")

    def test_an_empty_text_leaves_the_part_empty(self) -> None:
        text, _ = replace_amendable(AMENDABLE_TEXT, "Records", "")
        self.assertEqual(remove_amendable(text)[0], "Start.\nEnd.\n")

    def test_a_part_that_is_absent_or_a_broken_text_is_not_found(self) -> None:
        self.assertEqual(replace_amendable(AMENDABLE_TEXT, "Report", "x"), (AMENDABLE_TEXT, False))
        self.assertEqual(replace_amendable("<!-- /amendable -->", "Records", "x"), ("<!-- /amendable -->", False))


if __name__ == "__main__":
    unittest.main()
