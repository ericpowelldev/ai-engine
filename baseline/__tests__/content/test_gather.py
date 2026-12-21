"""Tests of gathering content by content-type from the loaded modules."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from pathlib import Path
from typing import Iterable, Optional

from baseline.content.gather import LIMITS_OPTION, gather_content, handled_content_types, handler_limits
from baseline.issues.issues import Issues
from baseline.modules.declaration import ModuleDeclaration
from baseline.profiles.load_order import LoadOrderEntry
from baseline.profiles.resolve import LoadedModule

# CONSTANTS ---------------------------------------------------------------- #

FIXTURES = Path(__file__).resolve().parents[2] / "__fixtures__" / "content"
STONES = FIXTURES / "stones"
BRINGER = FIXTURES / "bringer"
DECLARATION = {"name": "stones", "path": "content/stones", "on_demand": True, "validator": "utils/stones/validate.py"}
KNOWN_BRANDS = ("brandx",)

# HELPERS ---------------------------------------------------------------- #


def loaded(name: str, folder: Path, content_types: Iterable[dict] = (), settings: Optional[dict] = None) -> LoadedModule:
    """Build a loaded module with only what gathering reads, with its resolved settings when given."""
    declaration = ModuleDeclaration(folder=folder, name=name, content_types=list(content_types))
    return LoadedModule(name, str(folder), declaration, LoadOrderEntry(str(folder)), settings=settings or {})


def sources(issues: Issues) -> list:
    """List the source of each issue."""
    return [issue.source for issue in issues]


# CORE - GATHER TESTS ---------------------------------------------------------------- #


class HandlerTest(unittest.TestCase):
    def test_the_module_listed_last_that_declares_a_type_handles_it(self) -> None:
        first = loaded("first", STONES, [DECLARATION])
        second = loaded("second", STONES, [dict(DECLARATION, on_demand=False, validator="utils/stones/validate_marked.py")])
        issues = Issues()
        stones = gather_content([first, second], KNOWN_BRANDS, issues)["stones"]
        self.assertEqual(stones.handler, "second")
        self.assertFalse(stones.on_demand)
        self.assertTrue(all(entry.fields.get("marked") for entry in stones.entries.values()))

    def test_handlers_are_known_before_any_content_is_read(self) -> None:
        handled = handled_content_types([loaded("bringer", BRINGER), loaded("stones", STONES, [DECLARATION])])
        self.assertEqual(handled["stones"].handler, "stones")
        self.assertEqual(handled["stones"].entries, {})


class GatherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.issues = Issues()
        modules = [loaded("bringer", BRINGER), loaded("stones", STONES, [DECLARATION])]
        cls.stones = gather_content(modules, KNOWN_BRANDS, cls.issues)["stones"]

    def test_a_handler_listed_after_the_bringer_reads_its_content(self) -> None:
        self.assertEqual(self.stones.entries["beta"].module, "bringer")

    def test_a_later_module_replaces_an_entry_and_takes_its_place(self) -> None:
        self.assertEqual(list(self.stones.entries), ["beta", "alpha", "gamma"])
        self.assertEqual(self.stones.entries["alpha"].module, "stones")

    def test_invalid_entries_are_issues_and_hidden_items_are_not_read(self) -> None:
        listed = sources(self.issues)
        self.assertIn("module stones stones/alpha.json delta", listed)
        self.assertIn("module stones stones/alpha.json epsilon", listed)
        self.assertIn("module stones stones/alpha.json", listed)
        self.assertNotIn("hidden", self.stones.entries)

    def test_content_that_no_module_handles_is_one_warning(self) -> None:
        self.assertEqual(sources(self.issues).count("content-type pebbles"), 1)


class GatherProblemsTest(unittest.TestCase):
    def test_a_validator_that_does_not_load_is_an_issue_and_gathers_nothing(self) -> None:
        issues = Issues()
        gathered = gather_content([loaded("stones", STONES, [dict(DECLARATION, validator="utils/none.py")])], KNOWN_BRANDS, issues)
        self.assertEqual(gathered["stones"].entries, {})
        self.assertEqual(sources(issues), ["module stones stones"])

    def test_the_limits_of_a_type_reach_its_validator(self) -> None:
        issues = Issues()
        limits = {"stones": {"max_text": 1}}
        gathered = gather_content([loaded("stones", STONES, [DECLARATION])], KNOWN_BRANDS, issues, limits.get)
        self.assertEqual(gathered["stones"].entries, {})
        self.assertTrue(any("over the limit" in issue.message for issue in issues))

    def test_the_limits_option_of_the_handling_module_reaches_its_validator(self) -> None:
        issues = Issues()
        modules = [loaded("stones", STONES, [DECLARATION], {LIMITS_OPTION: {"max_text": 1}})]
        gathered = gather_content(modules, KNOWN_BRANDS, issues, handler_limits(modules))
        self.assertEqual(gathered["stones"].entries, {})
        self.assertTrue(any("over the limit" in issue.message for issue in issues))

    def test_two_modules_with_unhandled_content_give_one_warning_naming_both(self) -> None:
        issues = Issues()
        gather_content([loaded("one", BRINGER), loaded("two", BRINGER)], KNOWN_BRANDS, issues)
        warnings = [issue for issue in issues if issue.source == "content-type pebbles"]
        self.assertEqual(len(warnings), 1)
        self.assertIn("one, two", warnings[0].message)

    def test_a_folder_at_a_declared_path_is_handled_whatever_the_type_is_named(self) -> None:
        issues = Issues()
        gather_content([loaded("stones", STONES, [dict(DECLARATION, name="rocks")])], KNOWN_BRANDS, issues)
        self.assertNotIn("content-type stones", sources(issues))


class HandlerLimitsTest(unittest.TestCase):
    def test_a_type_gets_the_limits_of_its_handler_only(self) -> None:
        first = loaded("first", STONES, [DECLARATION], {LIMITS_OPTION: {"max_text": 1}})
        second = loaded("second", STONES, [DECLARATION], {LIMITS_OPTION: {"max_text": 2}})
        bringer = loaded("bringer", BRINGER, (), {LIMITS_OPTION: {"max_text": 3}})
        limits = handler_limits([first, second, bringer])
        self.assertEqual(limits("stones"), second.settings[LIMITS_OPTION])
        self.assertEqual(limits("pebbles"), {})

    def test_limits_that_are_missing_or_no_object_are_empty_and_a_change_to_the_given_limits_stays_in_them(self) -> None:
        for settings in ({}, {LIMITS_OPTION: ["max_text"]}):
            with self.subTest(settings=settings):
                self.assertEqual(handler_limits([loaded("stones", STONES, [DECLARATION], settings)])("stones"), {})
        module = loaded("stones", STONES, [DECLARATION], {LIMITS_OPTION: {"max_text": 1}})
        handler_limits([module])("stones")["max_text"] = 0
        self.assertEqual(module.settings[LIMITS_OPTION], {"max_text": 1})


if __name__ == "__main__":
    unittest.main()
