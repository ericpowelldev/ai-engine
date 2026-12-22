"""Tests of gathering content by content-type from the loaded modules."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Iterable, Optional

from baseline.__tests__.engine_test_helpers import write_json, write_text
from baseline.features.content.gather import LIMITS_OPTION, gather_content, handled_content_types, handler_limits
from baseline.features.content.item_feature import is_item_on
from baseline.features.issues.issues import Issues
from baseline.features.modules.declaration import ModuleDeclaration
from baseline.features.profiles.load_order import LoadOrderEntry
from baseline.features.profiles.resolve import LoadedModule

# CONSTANTS ---------------------------------------------------------------- #

FIXTURES = Path(__file__).resolve().parents[3] / "__fixtures__" / "features" / "content"
STONES = FIXTURES / "stones"
BRINGER = FIXTURES / "bringer"
DECLARATION = {"name": "stones", "path": "content/stones", "validator": "features/stones/validate.py"}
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
        second = loaded("second", STONES, [dict(DECLARATION, validator="features/stones/validate_marked.py")])
        issues = Issues()
        stones = gather_content([first, second], KNOWN_BRANDS, issues)["stones"]
        self.assertEqual(stones.handler, "second")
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

    def test_the_entry_a_later_module_replaces_is_kept_in_replaced(self) -> None:
        self.assertEqual([entry.name for entry in self.stones.replaced], ["alpha"])
        self.assertEqual(self.stones.replaced[0].module, self.stones.entries["beta"].module)

    def test_invalid_entries_are_issues_and_hidden_items_are_not_read(self) -> None:
        listed = sources(self.issues)
        self.assertIn("module stones stones/alpha.json delta", listed)
        self.assertIn("module stones stones/alpha.json epsilon", listed)
        self.assertIn("module stones stones/alpha.json", listed)
        self.assertNotIn("hidden", self.stones.entries)


class GatherProblemsTest(unittest.TestCase):
    def test_a_validator_that_does_not_load_is_an_issue_and_gathers_nothing(self) -> None:
        issues = Issues()
        gathered = gather_content([loaded("stones", STONES, [dict(DECLARATION, validator="features/none.py")])], KNOWN_BRANDS, issues)
        self.assertEqual(gathered["stones"].entries, {})
        self.assertEqual(sources(issues), ["module stones stones"])

    def test_the_limits_of_a_type_reach_its_validator(self) -> None:
        issues = Issues()
        modules = [loaded("stones", STONES, [DECLARATION], {LIMITS_OPTION: {"stones": {"max_text": 1}}})]
        gathered = gather_content(modules, KNOWN_BRANDS, issues)
        self.assertEqual(gathered["stones"].entries, {})
        self.assertTrue(any("over the limit" in issue.message for issue in issues))

    def test_two_types_of_one_module_each_get_their_own_limits(self) -> None:
        kinds = [DECLARATION, dict(DECLARATION, name="gems")]
        for limited, other in (("stones", "gems"), ("gems", "stones")):
            with self.subTest(limited=limited):
                gathered = gather_content([loaded("stones", STONES, kinds, {LIMITS_OPTION: {limited: {"max_text": 1}}})], KNOWN_BRANDS, Issues())
                self.assertEqual(gathered[limited].entries, {})
                self.assertTrue(gathered[other].entries)

    def test_content_that_no_module_handles_gives_no_issue(self) -> None:
        issues = Issues()
        gather_content([loaded("one", BRINGER), loaded("two", BRINGER)], KNOWN_BRANDS, issues)
        self.assertEqual(list(issues), [])


class FeatureTest(unittest.TestCase):
    def test_a_skill_of_an_item_whose_folder_states_a_feature_that_is_off_is_left_out(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_json(root / "module.json", {})
            write_text(root / "features/stones/validate.py", 'def validate(path, limits):\n    return [{"name": path.name, "fields": {"skills": {"cut": {}, "polish": {}}}}], []\n')
            write_text(root / "content/stones/item/skills/cut/README.md", "---\nfeature: quarry\n---\n\nCut.\n")
            write_text(root / "content/stones/item/skills/polish/README.md", "Polish.\n")
            module = loaded("stones", root, [DECLARATION])
            for on, kept in ((True, ["cut", "polish"]), (False, ["polish"])):
                with self.subTest(on=on):
                    module.declaration.features = {"quarry": on}
                    entry = gather_content([module], KNOWN_BRANDS, Issues())["stones"].entries["item"]
                    self.assertEqual(list(entry.fields["skills"]), kept)

    def test_only_the_baseline_handles_the_amendments(self) -> None:
        amendments = dict(DECLARATION, name="amendments")
        baseline = loaded("baseline", STONES, [amendments])
        baseline.entry = LoadOrderEntry(str(STONES), is_baseline=True)
        issues = Issues()
        handled = handled_content_types([baseline, loaded("other", STONES, [amendments])], issues)
        self.assertEqual(handled["amendments"].handler, "baseline")
        self.assertEqual(sources(issues), ["module other"])

    def test_a_skill_of_an_item_with_a_wrong_routing_name_is_an_issue_and_left_out(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            write_json(root / "module.json", {})
            write_text(root / "features/stones/validate.py", 'def validate(path, limits):\n    return [{"name": path.name, "fields": {"skills": {"cut": {"wiring": {"platforms": ["moon"]}}, "polish": {}}}}], []\n')
            write_text(root / "content/stones/item/README.md", "Item.\n")
            issues = Issues()
            [entry] = gather_content([loaded("own", root, [DECLARATION])], KNOWN_BRANDS, issues)["stones"].entries.values()
            self.assertEqual(list(entry.fields["skills"]), ["polish"])
            [issue] = issues.as_dicts()
            self.assertIn("skills/cut", issue["source"])
            self.assertIn("moon", issue["message"])

    def test_a_type_of_a_feature_that_is_off_is_not_declared(self) -> None:
        module = loaded("stones", STONES, [dict(DECLARATION, feature="quarry")])
        for on in (True, False):
            module.declaration.features = {"quarry": on}
            self.assertEqual(list(handled_content_types([module])), ["stones"] if on else [])

    def test_an_item_of_a_json_file_a_document_or_a_folder_goes_with_its_feature_and_an_unknown_feature_is_an_issue(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            json_item, document, folder_item = root / "a.json", root / "b.md", root / "c"
            for feature, on, count in (("quarry", True, 0), ("river", False, 0), ("lake", False, 1)):
                write_json(json_item, {"feature": feature})
                write_text(document, f"---\nfeature: {feature}\n---\n\nText.\n")
                write_text(folder_item / "README.md", f"---\nfeature: {feature}\n---\n\nText.\n")
                for item in (json_item, document, folder_item):
                    with self.subTest(feature=feature, item=item.name):
                        issues = Issues()
                        self.assertEqual(is_item_on(item, {"quarry": True, "river": False}, "an item", issues), on)
                        self.assertEqual(len(issues), count)

    def test_an_item_that_states_no_feature_is_used(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            write_text(Path(folder) / "a.md", "No frontmatter.\n")
            write_text(Path(folder) / "b.json", "[1]")
            for name in ("a.md", "b.json", "missing"):
                self.assertTrue(is_item_on(Path(folder) / name, {}, "an item", Issues()))


class HandlerLimitsTest(unittest.TestCase):
    def test_a_type_gets_the_limits_of_its_handler_only(self) -> None:
        first = loaded("first", STONES, [DECLARATION], {LIMITS_OPTION: {"stones": {"max_text": 1}}})
        second = loaded("second", STONES, [DECLARATION], {LIMITS_OPTION: {"stones": {"max_text": 2}, "pebbles": {"max_text": 4}}})
        bringer = loaded("bringer", BRINGER, (), {LIMITS_OPTION: {"stones": {"max_text": 3}}})
        limits = handler_limits([first, second, bringer])
        self.assertEqual(limits("stones"), second.settings[LIMITS_OPTION]["stones"])
        self.assertEqual(limits("pebbles"), {})

    def test_limits_that_are_missing_or_no_object_are_empty_and_a_change_to_the_given_limits_stays_in_them(self) -> None:
        for settings in ({}, {LIMITS_OPTION: ["max_text"]}, {LIMITS_OPTION: {"stones": 3}}, {LIMITS_OPTION: {"max_text": 1}}):
            with self.subTest(settings=settings):
                self.assertEqual(handler_limits([loaded("stones", STONES, [DECLARATION], settings)])("stones"), {})
        module = loaded("stones", STONES, [DECLARATION], {LIMITS_OPTION: {"stones": {"max_text": 1}}})
        handler_limits([module])("stones")["max_text"] = 0
        self.assertEqual(module.settings[LIMITS_OPTION], {"stones": {"max_text": 1}})


class CutPercentTest(unittest.TestCase):
    def baseline(self, stated: object) -> LoadedModule:
        """Build a loaded baseline whose default percentage is 20, with the percentage it states."""
        module = loaded("baseline", STONES, settings={"caps": {"cut_percent": stated}})
        module.entry = LoadOrderEntry(str(STONES), is_baseline=True)
        module.declaration.options = {"caps": {"cut_percent": 20}}
        return module

    def test_every_type_gets_the_percentage_of_the_baseline_with_its_limits(self) -> None:
        stones = loaded("stones", STONES, [DECLARATION], {LIMITS_OPTION: {"stones": {"max_text": 1}}})
        self.assertEqual(handler_limits([self.baseline(5), stones])("stones"), {"max_text": 1, "cut_percent": 5})

    def test_an_unusable_percentage_takes_the_default_with_one_issue(self) -> None:
        modules = [self.baseline(100), loaded("stones", STONES, [DECLARATION, dict(DECLARATION, name="gems")])]
        issues = Issues()
        gather_content(modules, KNOWN_BRANDS, issues)
        own = [issue for issue in issues.as_dicts() if "caps.cut_percent" in issue["message"]]
        self.assertEqual(len(own), 1)
        self.assertEqual(handler_limits(modules)("stones"), {"cut_percent": 20})


if __name__ == "__main__":
    unittest.main()
