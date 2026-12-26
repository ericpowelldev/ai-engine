"""Test of wiring this module: a temporary profile that loads it, a fixture that handles the skills, and an agent's module wires with no issue, on a temporary engine root and home, and the line that starts each script in the wired skills runs as written."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import re
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.__tests__.engine_test_helpers import WIRING_ENGINE_PARTS, LoadedModule, agent_module_folder, stock_brand, wire_temporary_profile
from baseline.features.launching.variables import session_variables
from baseline.file_names import TEMPLATES_FOLDER_NAME
from lib.__tests__.environments import system_variables
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[1]
BRAND = stock_brand()
SKILL_HANDLER_FOLDER = MODULE_FOLDER / "__fixtures__" / "content" / "skill-handler"
SKILLS = ("create-module", "create-profile", "doctor", "entry", "retro", "study")
PLACEHOLDER_START = "{{"
SCRIPT_TIMEOUT_SECONDS = 60
FENCE_PATTERN = re.compile(r"^ *```.*?^ *```", re.MULTILINE | re.DOTALL)

# The arguments that stand in for what a skill leaves to be filled after its start line, by the script or the word that the line ends with. `{folder}` is a temporary folder.
ARGUMENTS = {
    "create-module": ["--folder", "{folder}/made-module", "--name", "made"],
    "create-profile": ["--folder", "{folder}/made-profile", "--name", "made"],
    "doctor.py": ["--repair"],
    "entry_context.py": ["skills", "entry"],
    "examples.py": ["--module", "{folder}/made-module"],
    "find-mentions": ["entry"],
    "load-order": ["--profile", "{folder}/made-profile"],
    "register": ["{folder}/project"],
    "setup": ["{folder}/made-process", "--name", "first"],
    "study_places.py": [],
    "wire": ["--dry-run"],
}

# HELPERS ---------------------------------------------------------------- #


def start_lines(text: str, start: str) -> List[str]:
    """Give each span in backticks of a text that starts a script, with `start` as the beginning of such a line."""
    return [span for span in re.findall(r"`([^`\n]+)`", text) if span.startswith(start)]


def words_of_line(line: str, folder: Path) -> List[str]:
    """Give the words of a start line as written, up to its first option or part left to be filled, followed by the arguments that stand in for the rest."""
    words = shlex.split(re.split(r" (?:--(?!wired)|<|\[)", line)[0])
    name = next(Path(word).name for word in reversed(words) if Path(word).name in ARGUMENTS)
    return words + [argument.format(folder=folder) for argument in ARGUMENTS[name]]


# CORE - TESTS ---------------------------------------------------------------- #


class AuthoringWiringTest(unittest.TestCase):
    def test_the_module_wires_with_no_issue_and_each_start_line_in_its_skills_runs(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        modules = [LoadedModule(SKILL_HANDLER_FOLDER), LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(root, BRAND, modules, engine_parts=(*WIRING_ENGINE_PARTS, TEMPLATES_FOLDER_NAME))
        self.assertEqual(wiring.result.issues.as_dicts(), [])
        texts = {path.parent.name: path.read_text(encoding="utf-8") for path in wiring.wired_folder.rglob("SKILL.md")}
        self.assertLessEqual(set(SKILLS), set(texts))
        # A code fence shows a placeholder as literal text.
        self.assertFalse([name for name, text in texts.items() if PLACEHOLDER_START + "SCRIPT:" in FENCE_PATTERN.sub("", text)])

        start = run_line(str(wiring.engine), wiring.wired_folder, MODULE_FOLDER, "study").split(" run ")[0] + " run "
        lines = [line for name in SKILLS for line in start_lines(texts[name], start)]
        self.assertTrue(lines)
        environment = {**system_variables(), **session_variables(str(wiring.profile), None, str(wiring.wired_folder), str(wiring.engine), BRAND), "HOME": str(wiring.home), "PATH": str(root / "programs"), "PYTHONDONTWRITEBYTECODE": "1"}
        (root / "project").mkdir()
        (root / "project" / ".profile").mkdir()
        (root / "project" / ".profile" / "profile.json").write_text('{"name": "project"}', encoding="utf-8")
        commands = dict.fromkeys(tuple(words_of_line(line, root)) for line in lines)
        # The profile is created before the lines that read it.
        for words in sorted(commands, key=lambda words: "create-profile" not in words):
            with self.subTest(words=words):
                if os.name == "nt" and "setup" in words:
                    self.skipTest("on Windows, setup reads the values of the real account, which no temporary home replaces")
                done = subprocess.run(words, stdin=subprocess.DEVNULL, capture_output=True, text=True, env=environment, cwd=str(root), timeout=SCRIPT_TIMEOUT_SECONDS)
                # The doctor exits 1 while a point of the temporary profile fails, and setup while the change to the machine, which nobody accepts here, is left to do.
                allowed = (0, 1) if words[-1] == "--repair" or "setup" in words else (0,)
                self.assertIn(done.returncode, allowed, done.stdout + done.stderr)
                self.assertNotIn("Traceback", done.stderr)
        self.assertTrue((root / "made-module" / "module.json").is_file())
        self.assertTrue((root / "made-profile" / "profile.json").is_file())
        self.assertEqual((root / "made-process" / "profiles" / "first" / "profile.json").is_file(), os.name != "nt")


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
