"""Tests of the wired text of the skill `cold-wrap`: it names no skill that the agent cannot start, with the feature `wrap` on and off."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import tempfile
import unittest
from pathlib import Path

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, stock_brand, files_under, wire_temporary_profile

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[4]
SKILL_HANDLER = MODULE_FOLDER / "__fixtures__" / "content" / "skill-handler"
SKILLS_FOLDER = MODULE_FOLDER / "content" / "skills"
SKILL = "cold-wrap"
# The names of the module's skills that only the architect starts.
ARCHITECT_SKILLS = [path.parent.name for path in SKILLS_FOLDER.glob("*/README.md") if re.search(r"^triggered_by: architect$", path.read_text(encoding="utf-8"), re.MULTILINE)]

# CORE - TESTS ---------------------------------------------------------------- #


class ColdWrapSkillTest(unittest.TestCase):
    def test_the_wired_text_names_no_skill_that_the_agent_cannot_start(self) -> None:
        self.assertTrue(ARCHITECT_SKILLS)
        for wrap in (True, False):
            with self.subTest(wrap=wrap):
                temporary = tempfile.TemporaryDirectory()
                self.addCleanup(temporary.cleanup)
                modules = [LoadedModule(MODULE_FOLDER, options={"features": {"wrap": wrap}}), LoadedModule(SKILL_HANDLER), LoadedModule(agent_module_folder(stock_brand()))]
                result = wire_temporary_profile(Path(os.path.realpath(temporary.name)), stock_brand(), modules).result
                self.assertEqual(result.issues.as_dicts(), [])
                [wired] = [path for path in files_under(result.wired_folder) if SKILL in Path(path).parts and path.endswith(".md")]
                text = (result.wired_folder / wired).read_text(encoding="utf-8")
                for name in ARCHITECT_SKILLS:
                    # A brand writes a reference to a skill that the architect starts as its slash name.
                    self.assertIsNone(re.search(rf"(?<![\w/.-])/{re.escape(name)}(?![\w/-])", text), name)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
