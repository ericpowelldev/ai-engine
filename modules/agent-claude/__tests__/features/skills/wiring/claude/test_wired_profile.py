"""Tests of a small profile wired whole: every file that a session of Claude reads, what a reference to each skill becomes, and the scripts that start with no permission prompt."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, wire_temporary_profile, write_json, write_text
from lib.runs.runs import double_quoted_run_line, run_line

from .....wiring_test_kit import BRAND, MODULE_FOLDER, brand_fixtures_folder

# CONSTANTS ---------------------------------------------------------------- #

BAKERY = brand_fixtures_folder("skills") / "bakery-day"

# CORE - WIRED PROFILE TESTS ---------------------------------------------------------------- #


class WiredProfileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.wiring = wire_temporary_profile(Path(os.path.realpath(temp.name)), BRAND, [LoadedModule(BAKERY), LoadedModule(MODULE_FOLDER)])
        cls.wired = cls.wiring.wired_folder
        cls.allowed = json.loads(cls.read("settings.json"))["permissions"]["allow"]

    @classmethod
    def read(cls, path: str) -> str:
        """Read a file of the wired folder."""
        return (cls.wired / path).read_text(encoding="utf-8")

    def start_lines(self, script: str) -> list:
        """Give the two forms of the line that starts a script of the fixture module."""
        return [build(self.wiring.engine, self.wired, BAKERY, script) for build in (run_line, double_quoted_run_line)]

    def test_each_file_of_a_session_is_written_without_an_issue(self) -> None:
        self.assertEqual(self.wiring.result.issues.as_dicts(), [])
        skills = [f"skills/{name}/SKILL.md" for name in ("count-till", "dough-facts", "open-shop", "weigh-flour")]
        for path in ("CLAUDE.md", "launch-facts.json", "settings.json", "written-settings.json", *skills):
            self.assertTrue((self.wired / path).is_file(), path)
        self.assertFalse((self.wired / "commands").exists())
        # No module hands the pointers, so no rule file points to a skill.
        self.assertFalse((self.wired / "rules").exists())

    def test_a_reference_is_a_slash_name_or_tells_the_agent_to_load_a_skill_that_has_none(self) -> None:
        self.assertIn("Start with /open-shop, then /count-till, the skill dough-facts, and the skill weigh-flour.", self.read("CLAUDE.md"))

    def test_the_script_of_a_skill_is_allowed_in_the_line_that_the_skill_states(self) -> None:
        plain, quoted = self.start_lines("content/skills/count-till/scripts/count.py")
        self.assertIn(f"Run {plain}.", self.read("skills/count-till/SKILL.md"))
        for line in (plain, quoted):
            self.assertIn(f"Bash({line})", self.allowed)
            self.assertIn(f"Bash({line} *)", self.allowed)

    def test_only_a_named_script_and_a_script_of_a_skill_or_of_a_feature_that_is_on_are_allowed(self) -> None:
        scripts = ("bake", "content/skills/count-till/scripts/count.py", "features/day/scripts/report.py")
        lines = [line for script in scripts for line in self.start_lines(script)]
        started = [rule for rule in self.allowed if rule.startswith("Bash(") and str(BAKERY) in rule]
        self.assertEqual(sorted(started), sorted({rule for line in lines for rule in (f"Bash({line})", f"Bash({line} *)")}))

    def test_no_script_of_the_baseline_is_allowed(self) -> None:
        self.assertFalse([rule for rule in self.allowed if rule.startswith("Bash(") and f"{self.wiring.engine / 'baseline'}" in rule])


class OnDemandEntryTest(unittest.TestCase):
    def test_an_entry_of_a_type_loaded_on_demand_is_a_skill_file_with_no_wiring_code_and_no_other_module(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(os.path.realpath(temporary))
            module = root / "seed-library"
            content_type = {"name": "varieties", "path": "content/varieties", "on_demand": True, "validator": "validate.py"}
            write_json(module / "module.json", {"name": "seed-library", "features": {"day": True}, "content_types": [content_type]})
            fields = '{"description": "How to sow beans.", "body": "Soak them first.", "filetypes": ["*.sow"]}'
            write_text(module / "validate.py", f"def validate(path, limits):\n    return [{{'name': path.stem, 'fields': {fields}}}], []\n")
            write_text(module / "content" / "varieties" / "beans.md", "beans\n")
            # A skill that the module hands, as no content-type of it loads on demand.
            handing = "from lib.forms.skill import SKILL, build_skill\n\n\ndef hand_plot(context):\n    context.handoffs.hand(SKILL, build_skill('plot', 'How to mark a plot.', 'Sow with {{SKILL:beans}}, then {{SKILL:plot}}.'))\n\n\nHAND = [hand_plot]\n"
            write_text(module / "features" / "day" / "wiring" / "shared" / "connectors.py", handing)
            wiring = wire_temporary_profile(root, BRAND, [LoadedModule(module), LoadedModule(MODULE_FOLDER)])
            self.assertEqual(wiring.result.issues.as_dicts(), [])
            skill = (wiring.wired_folder / "skills" / "beans" / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("How to sow beans.", skill)
            self.assertIn("Soak them first.", skill)
            self.assertIn("Sow with /beans, then /plot.", (wiring.wired_folder / "skills" / "plot" / "SKILL.md").read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
