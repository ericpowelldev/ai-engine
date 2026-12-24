"""Tests of the texts of a project's launchers."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import unittest

from baseline.features.launching.project_launcher_texts import SYNC_WORDS, cmd_text

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"

# CORE - BATCH TEXT TESTS ---------------------------------------------------------------- #


class CmdTextTest(unittest.TestCase):
    def test_a_batch_file_for_a_path_beyond_ascii_sets_the_code_page_first(self) -> None:
        plain = cmd_text("launch_a", "engine", "process/profiles/shop", BRAND, False)
        accented = cmd_text("launch_a", "engine", "process/profiles/café", BRAND, False)
        self.assertNotIn("chcp", plain)
        self.assertLess(accented.index("chcp 65001"), accented.index("café"))

    def test_the_engine_is_synced_before_the_launch_in_a_call_that_returns(self) -> None:
        lines = cmd_text("launch_a", "100% engine", "process/profiles/shop", BRAND, False).splitlines()
        [sync] = [index for index, line in enumerate(lines) if SYNC_WORDS[0] in line]
        [launch] = [index for index, line in enumerate(lines) if '"launch"' in line]
        self.assertLess(sync, launch)
        self.assertTrue(lines[sync].startswith("call "), lines[sync])
        self.assertIn('set "engine_script=100%% engine\\engine.py"', lines[:sync])
        self.assertFalse(any("ERRORLEVEL" in line or "||" in line for line in lines[sync:launch]))


if __name__ == "__main__":
    unittest.main()
