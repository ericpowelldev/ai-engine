"""Tests of the allow rules: the one rule of the scripts, the places of the engine, and the places that another rule covers."""

# IMPORTS ---------------------------------------------------------------- #

import unittest
from types import SimpleNamespace

from baseline.__tests__.engine_test_helpers import wiring_file
from baseline.features.wiring.session_context import Handoffs, ModuleHandoffs, SessionEnvs
from lib.runs.runs import run_line

from .....wiring_test_kit import BRAND, MODULE_FOLDER

# VARIABLES ---------------------------------------------------------------- #

RULES = wiring_file(MODULE_FOLDER, "settings", BRAND, "allow_rules")

# HELPERS ---------------------------------------------------------------- #


def context_of(*module_folders: str, engine_root: str = "/my engine", data_folder: str = "/my data") -> SimpleNamespace:
    """Build what the rules read of a context, with the given module folders."""
    return SimpleNamespace(
        places=SimpleNamespace(engine_root=engine_root, profile_folder="/my profile", project_profile_folder=None, sessions_folder="/my sessions", module_data_folder=data_folder),
        writer=SimpleNamespace(wired_folder="/my wired"),
        modules=[SimpleNamespace(key=folder, folder=folder) for folder in module_folders],
        brand=BRAND,
        envs=SessionEnvs({}, frozenset()),
        issues=SimpleNamespace(module_source=str),
        handoffs=ModuleHandoffs(Handoffs(), "agent"),
    )


def allowing(*rules: str) -> list:
    """Give the settings of a document that allows the rules."""
    return [{"permissions": {"allow": list(rules)}}]


# CORE - TESTS ---------------------------------------------------------------- #


class ScriptAllowRuleTest(unittest.TestCase):
    def test_one_rule_covers_the_run_lines_however_many_modules_are_loaded(self) -> None:
        context = context_of("/a module", "/b module", "/c module")
        RULES.hand_allow_rules(context)
        (entry,) = context.handoffs.get("claude_settings")
        (rule,) = [rule for rule in entry["settings"]["permissions"]["allow"] if rule.startswith("Bash(")]
        start = rule[len("Bash(") : -len(" *)")]
        for module in context.modules:
            self.assertTrue(run_line("/my engine", "/my wired", module.folder, "s", ["a"]).startswith(start + " "))


class PlaceAllowRulesTest(unittest.TestCase):
    def test_the_places_of_the_engine_are_readable_and_only_the_data_folder_of_the_modules_is_writable(self) -> None:
        rules = RULES.place_allow_rules(context_of("/a module"))
        readable = ("my engine", "my wired", "my profile", "my sessions", "my data", "a module")
        self.assertEqual(rules, [*(f"Read(//{place}/**)" for place in readable), "Edit(//my data/**)"])

    def test_a_place_under_another_place_or_named_twice_gets_no_rule_of_its_own(self) -> None:
        rules = RULES.place_allow_rules(context_of("/my engine/modules/a", "/m", "/m"))
        self.assertNotIn("Read(//my engine/modules/a/**)", rules)
        self.assertEqual(rules.count("Read(//m/**)"), 1)

    def test_a_document_rule_of_the_folder_or_a_parent_covers_a_place_of_its_tool(self) -> None:
        context = context_of("/work/kit/a", engine_root="/work/engine", data_folder="/work/data")
        rules = RULES.place_allow_rules(context, allowing("Read(//work/**)", "Edit(//work/data/**)"))
        self.assertEqual([rule for rule in rules if "//work" in rule], [])

    def test_a_place_on_a_drive_is_covered_by_its_parent_in_the_form_that_claude_matches(self) -> None:
        rules = RULES.place_allow_rules(context_of("D:\\kit\\modules\\a", "D:\\other", engine_root="D:\\kit"), allowing("Read(//d/other/**)"))
        self.assertEqual([rule for rule in rules if "//d/" in rule or "D:" in rule], ["Read(//d/kit/**)"])

    def test_a_sibling_with_the_same_text_prefix_covers_nothing(self) -> None:
        rules = RULES.place_allow_rules(context_of("/a/bc", "/a/b"), allowing("Read(//a/b/**)"))
        self.assertIn("Read(//a/bc/**)", rules)
        self.assertNotIn("Read(//a/b/**)", rules)

    def test_a_rule_of_one_tool_does_not_cover_the_other_and_another_form_covers_nothing(self) -> None:
        context = context_of("/a module")
        plain = RULES.place_allow_rules(context)
        self.assertIn("Edit(//my data/**)", RULES.place_allow_rules(context, allowing("Read(//my data/**)")))
        self.assertIn("Read(//my data/**)", RULES.place_allow_rules(context, allowing("Edit(//my data/**)")))
        self.assertEqual(RULES.place_allow_rules(context, allowing("Read(/a module/**)", "Read(//a*/**)", "Read(//a module/*.md)")), plain)


if __name__ == "__main__":
    unittest.main()
