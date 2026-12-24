"""Tests of the amendments on single texts, and of a wiring that amends a text of each kind of name."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List

from baseline.__tests__.engine_test_helpers import LoadedModule, module_source, wire_temporary_profile, write_json, write_text
from baseline.features.amendments.amendments import PART_SEPARATOR, TextAmendments, final_text
from baseline.features.amendments.validate import ACTION_ADDS, ACTION_REMOVES, ACTION_REPLACES
from baseline.features.content.entry import Entry
from baseline.features.issues.issues import Issues
from baseline.features.placeholders.placeholders import NO_VALUE_TEXT
from baseline.features.wired_folder.log import read_log
from baseline.file_names import MODULE_FILE_NAME, WIRING_LOG_PATH

# CONSTANTS ---------------------------------------------------------------- #

ORDER_BOOK = Path(__file__).resolve().parents[3] / "__fixtures__" / "features" / "amendments" / "order-book"
MARKED = "<!-- amendable: Tip -->\nold\n<!-- /amendable -->"
FACTS = SimpleNamespace(name="doc")

# Each file of amendments with the name of the text that it changes, one of each kind of name.
targets: Dict[str, str] = {
    "wrap.md": "wrap",
    "wrap--prices.md": "wrap--prices",
    "swap-day/README.md": "swap-day--README",
    "swap-day/start.md": "swap-day--start",
    "swap-day/guests.md": "swap-day--guests",
    "swap-day/swap.md": "swap-day--swap",
    "swap-day--swap--table.md": "swap-day--swap--table",
    "notes.md": "notes",
}

# HELPERS ---------------------------------------------------------------- #


def section(action: str, text: str = "", part: str = "Tip") -> dict:
    """Build one section of an amendment."""
    return {"part": part, "action": action, "text": text}


def amendment(module: str, *sections: dict) -> Entry:
    """Build an amendment of a module on the text `doc`."""
    return Entry(f"/{module}/doc.md", module, {"target": FACTS.name, "parts": list(sections)})


# CORE - TESTS ---------------------------------------------------------------- #


class FinalTextTest(unittest.TestCase):
    def test_the_actions_apply_in_load_order_from_the_part_s_own_text(self) -> None:
        adds, removes, replaces = section(ACTION_ADDS, "more"), section(ACTION_REMOVES), section(ACTION_REPLACES, "new")
        cases: List[tuple] = [
            ([adds], PART_SEPARATOR.join(["own", "more"])),
            ([removes], ""),
            ([replaces], "new"),
            ([adds, replaces, adds], PART_SEPARATOR.join(["new", "more"])),
            ([adds, removes], ""),
            ([removes, adds], "more"),
        ]
        for sections, expected in cases:
            with self.subTest(actions=[item["action"] for item in sections]):
                self.assertEqual(final_text(" own\n", sections), expected)


class AmendTextTest(unittest.TestCase):
    def test_every_stretch_of_a_part_gets_the_final_text_of_the_first_and_a_fenced_marker_stays_literal(self) -> None:
        text = f"{MARKED}\n```\n{MARKED.replace('old', 'shown')}\n```\n{MARKED.replace('old', 'second')}\n"
        amended = TextAmendments([amendment("first", section(ACTION_ADDS, "more"))]).amend_text(text, FACTS, Issues())
        self.assertEqual(amended.count("old\n\nmore"), 2)
        self.assertNotIn("second", amended)
        self.assertIn("shown", amended)

    def test_a_part_that_is_not_marked_is_an_issue_once_per_amending_module_and_stays_unapplied(self) -> None:
        gone = section(ACTION_ADDS, "x", "Gone")
        amendments = TextAmendments([amendment("first", section(ACTION_ADDS, "more"), gone, gone), amendment("second", gone)])
        issues = Issues()
        self.assertIn("old\n\nmore", amendments.amend_text(MARKED, FACTS, issues))
        self.assertEqual(len(issues), 2)
        self.assertEqual(len(amendments.unapplied()), 3)
        self.assertTrue(all("Gone" in line for line in amendments.unapplied()))

    def test_a_text_with_no_marker_or_another_name_stays_as_it_is_without_an_issue(self) -> None:
        amendments = TextAmendments([amendment("first", section(ACTION_ADDS, "more"))])
        issues = Issues()
        self.assertEqual(amendments.amend_text("no markers", FACTS, issues), "no markers")
        self.assertEqual(amendments.amend_text(MARKED, SimpleNamespace(name="other"), issues), MARKED)
        self.assertEqual(len(issues), 0)
        self.assertEqual(len(amendments.unapplied()), 1)


class AddedCharsTest(unittest.TestCase):
    def added(self, *sections: dict, text: str = MARKED, times: int = 1) -> int:
        """Give how many characters the sections, each of a module of its own, added to a text that is seen a number of times."""
        amendments = TextAmendments([amendment(f"module-{index}", item) for index, item in enumerate(sections)])
        for _time in range(times):
            amendments.amend_text(text, FACTS, Issues())
        return amendments.added_chars[FACTS.name]

    def test_what_several_amendments_added_to_the_parts_of_a_text_is_one_number(self) -> None:
        more, tail = section(ACTION_ADDS, "more"), section(ACTION_ADDS, "and the tail", "Tail")
        both = f"{MARKED}\n{MARKED.replace('Tip', 'Tail')}\n"
        self.assertEqual(self.added(more, more, tail, text=both), len(PART_SEPARATOR) * 3 + len("more") * 2 + len("and the tail"))
        self.assertEqual(self.added(section(ACTION_REPLACES, "older")), len("older") - len("old"))

    def test_a_text_that_became_shorter_or_lost_its_part_has_nothing_added(self) -> None:
        for shorter in (section(ACTION_REPLACES, "o"), section(ACTION_REMOVES)):
            with self.subTest(action=shorter["action"]):
                self.assertEqual(self.added(shorter), 0)

    def test_a_text_that_is_seen_twice_is_counted_once(self) -> None:
        more = section(ACTION_ADDS, "more")
        self.assertEqual(self.added(more, times=2), self.added(more))

    def test_a_text_that_no_amendment_names_or_that_has_no_marker_has_no_number_and_the_numbers_are_read_only(self) -> None:
        amendments = TextAmendments([amendment("first", section(ACTION_ADDS, "more"))])
        amendments.amend_text(MARKED, SimpleNamespace(name="other"), Issues())
        amendments.amend_text("no markers", FACTS, Issues())
        self.assertEqual(dict(amendments.added_chars), {})
        with self.assertRaises(TypeError):
            amendments.added_chars[FACTS.name] = 1


class AmendmentsWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls._temp.cleanup)
        root = Path(os.path.realpath(cls._temp.name))
        cls.extra = root / "shop-extra"
        cls.place = cls.extra / "content" / "amendments"
        write_json(cls.extra / MODULE_FILE_NAME, {"name": "shop-extra", "features": {"evening": False, "morning": True}, "envs": {"SHOP": {"description": "The shop."}}})
        for file, target in targets.items():
            write_text(cls.place / file, f"---\nfeature: morning\n---\n\n## Tip (adds)\n\nAmended {target} for {{{{ENV:SHOP}}}}.\n")
        write_text(cls.place / "swap-day" / "end.md", "---\nfeature: evening\n---\n\n## Tip (adds)\n\nLock up.\n")
        write_text(cls.place / "opening.md", "## Tip (adds)\n\nUnlock the back door.\n")
        baseline = LoadedModule(Path("engine:baseline"))
        write_text(cls.place / "wrap--long.md", f"## Tip (adds)\n\n{'long ' * 50}\n")
        cls.result = wire_temporary_profile(root, "brandx", [baseline, LoadedModule(ORDER_BOOK), LoadedModule(cls.extra)], limits={"amendments": {"part": 200}}).result
        cls.seen = json.loads((cls.result.wired_folder / "seen.json").read_text(encoding="utf-8"))

    def test_a_text_of_each_kind_of_name_is_amended_before_its_placeholders_are_filled(self) -> None:
        self.assertEqual(set(self.seen), set(targets.values()))
        for target in targets.values():
            with self.subTest(target=target):
                self.assertTrue(self.seen[target].rstrip().endswith(f"\n\nAmended {target} for {NO_VALUE_TEXT}."), self.seen[target])
        unfilled = [issue for issue in self.result.issues.as_dicts() if "SHOP" in issue["message"]]
        self.assertEqual(len(unfilled), len(targets))
        self.assertFalse(any(module_source(self.extra) in issue["source"] for issue in unfilled))

    def test_the_cap_of_the_amendments_keeps_a_section_with_an_issue(self) -> None:
        over = [issue["source"] for issue in self.result.issues.as_dicts() if "SHOP" not in issue["message"]]
        self.assertEqual(over, [f"{module_source(self.extra)} amendments/wrap--long.md"])

    def test_an_amendment_of_an_absent_text_is_only_listed_and_one_of_a_feature_that_is_off_is_not(self) -> None:
        expected = [f"{self.place / 'opening.md'}: the part Tip of opening", f"{self.place / 'wrap--long.md'}: the part Tip of wrap--long"]
        self.assertEqual(self.result.unapplied_amendments, expected)
        self.assertEqual(read_log(self.result.wired_folder / WIRING_LOG_PATH).unapplied_amendments, expected)


if __name__ == "__main__":
    unittest.main()
