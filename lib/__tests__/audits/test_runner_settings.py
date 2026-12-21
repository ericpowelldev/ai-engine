"""Tests of the checks of an audit runner's settings: counts, worker tiers, the defaults of a module file, and the report."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from lib.audits.runner_settings import count_problems, default_sources, module_defaults, settings_report, tier_problems
from lib.forms.worker_tiers import WORKER_TIERS

# CONSTANTS ---------------------------------------------------------------- #

ROLES = ("reader", "verifier")

# CORE - TESTS ---------------------------------------------------------------- #


class RunnerSettingsTest(unittest.TestCase):
    def test_a_count_must_be_a_whole_number_above_zero(self) -> None:
        settings = {"good": 5, "zero": 0, "text": "5", "flag": True}
        problems = count_problems(settings, ["good", "zero", "text", "flag", "missing"])
        self.assertEqual([problem.split()[2] for problem in problems], ["zero", "text", "flag", "missing"])

    def test_each_role_needs_a_worker_tier(self) -> None:
        tier = WORKER_TIERS[0]
        self.assertEqual(tier_problems({"tiers": {"reader": tier, "verifier": tier}}, "tiers", ROLES), [])
        problems = tier_problems({"tiers": {"reader": "largest"}}, "tiers", ROLES)
        self.assertEqual(len(problems), 2)
        self.assertIn("tiers.reader", problems[0])
        self.assertEqual(tier_problems({"tiers": []}, "tiers", ROLES), ["the option tiers is not an object"])

    def test_each_path_of_the_defaults_has_the_source(self) -> None:
        sources = default_sources({"size": 1, "tiers": {"reader": "x"}, "empty": {}}, "module.json")
        self.assertEqual(sources, {"size": "module.json", "tiers.reader": "module.json", "empty": "module.json"})

    def test_the_defaults_are_the_options_of_a_module_file(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            module_file = Path(folder) / "module.json"
            module_file.write_text(json.dumps({"options": {"size": 1, "tiers": {"reader": "x"}}}), encoding="utf-8")
            defaults, sources = module_defaults(module_file)
        self.assertEqual(defaults, {"size": 1, "tiers": {"reader": "x"}})
        self.assertEqual(sources, {"size": "module.json", "tiers.reader": "module.json"})

    def test_a_module_file_that_cannot_be_read_gives_no_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            missing = Path(folder) / "module.json"
            self.assertEqual(module_defaults(missing), ({}, {}))
            missing.write_text("[1]", encoding="utf-8")
            self.assertEqual(module_defaults(missing), ({}, {}))

    def test_a_report_shows_the_settings_and_each_problem(self) -> None:
        tier = WORKER_TIERS[0]
        settings = {"size": 0, "tiers": {"reader": tier, "verifier": "largest"}}
        lines, problems = settings_report(settings, {"size": "module.json"}, ["size"], "tiers", ROLES)
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("size = "))
        self.assertEqual(len(problems), 2)
        self.assertIn("size", problems[0])
        self.assertIn("tiers.verifier", problems[1])
        self.assertEqual(settings_report({"size": 2, "tiers": {"reader": tier, "verifier": tier}}, {}, ["size"], "tiers", ROLES), ([], []))


if __name__ == "__main__":
    unittest.main()
