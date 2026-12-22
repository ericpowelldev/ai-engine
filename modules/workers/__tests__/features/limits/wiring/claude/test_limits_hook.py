"""Tests of the limits hook for Claude: the tier whose limits hold for a call by a subagent of a type."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from baseline.features.modules.module_code import import_module_file

# CONSTANTS ---------------------------------------------------------------- #

FEATURES_FOLDER = Path(__file__).resolve().parents[5] / "features"
LIMITS_HOOK = import_module_file(FEATURES_FOLDER / "limits" / "wiring" / "claude" / "limits_hook.py")
HOOK_ANSWER = import_module_file(FEATURES_FOLDER / "limits" / "wiring" / "claude" / "hook_answer.py")
RULES = import_module_file(FEATURES_FOLDER / "limits" / "limit_rules.py")
NAMES = import_module_file(FEATURES_FOLDER / "tiers" / "wiring" / "claude" / "worker_names.py")
GUIDANCE = import_module_file(FEATURES_FOLDER / "tiers" / "wiring" / "shared" / "tier_guidance.py")

# CORE - TESTS ---------------------------------------------------------------- #


class TierOfCallTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.wired = Path(temporary.name)

    def define_explorer(self) -> None:
        """Write a definition of the explorer into the temporary wired folder."""
        path = self.wired / NAMES.EXPLORER_FILE
        path.parent.mkdir(parents=True)
        path.write_text("", encoding="utf-8")

    def tier_of(self, agent_type: str) -> str:
        """Give the tier whose limits hold for a call by a subagent of a type."""
        call = HOOK_ANSWER.worker_call_of({"agent_type": agent_type})
        return RULES.tier_of_worker(LIMITS_HOOK.with_tier_name(call, self.wired).worker_type)

    def test_the_explorer_that_the_wired_folder_defines_has_the_limits_of_its_tier(self) -> None:
        self.define_explorer()
        self.assertEqual(self.tier_of(NAMES.EXPLORER_NAME), GUIDANCE.EXPLORER_TIER)

    def test_the_explorer_with_no_definition_counts_as_the_unnamed_tier(self) -> None:
        self.assertEqual(self.tier_of(NAMES.EXPLORER_NAME), RULES.UNNAMED_TIER)

    def test_a_subagent_of_another_type_counts_as_the_unnamed_tier(self) -> None:
        self.define_explorer()
        self.assertEqual(self.tier_of("general-purpose"), RULES.UNNAMED_TIER)
