"""Tests of the checks of an audit runner's settings: counts, worker tiers, the sources of the defaults, and a count on the command line."""

# IMPORTS ---------------------------------------------------------------- #

import argparse
import contextlib
import io
import unittest

from lib.audits.runner_settings import count_argument, count_problems, default_sources, tier_problems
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

    def test_a_count_argument_refuses_zero_and_text(self) -> None:
        parser = argparse.ArgumentParser(prog="inventory")
        parser.add_argument("--size", type=count_argument)
        self.assertEqual(parser.parse_args(["--size", "3"]).size, 3)
        for text in ("0", "three"):
            with self.subTest(text=text), self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                parser.parse_args(["--size", text])


if __name__ == "__main__":
    unittest.main()
