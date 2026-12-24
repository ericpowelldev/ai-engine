"""Tests of the script `agent-skills`, started through `engine.py run` on a wired temporary profile that hides some skills, with made-up transcripts that list skills of a module, an add-on, the project, the architect, the account, and the agent's program."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import List, Mapping, Optional, Tuple

from baseline.__tests__.engine_test_helpers import LoadedModule, wire_temporary_profile, wiring_file, write_json, write_text
from baseline.features.entry.script_output import FAILURE_EXIT_CODE
from baseline.features.entry.scripts.run import main
from baseline.features.launching.variables import ENGINE_ROOT_VARIABLE
from lib.sessions.values import SESSION_ID_VARIABLE

from .....wiring_test_kit import BRAND, MODULE_FOLDER, brand_fixtures_folder

# CONSTANTS ---------------------------------------------------------------- #

BAKERY = brand_fixtures_folder("skills") / "bakery-day"
BAKERY_SKILLS = ("count-till", "open-shop")
SKILL_TEXT = "---\ndescription: Made up.\n---\n\nDo it.\n"

# VARIABLES ---------------------------------------------------------------- #

SCRIPT = wiring_file(MODULE_FOLDER, "skills", BRAND, "agent_skills")
COSTLIER = SCRIPT.COSTLIER_HIDDEN_SKILLS[0]

# CORE - AGENT SKILLS TESTS ---------------------------------------------------------------- #


class AgentSkillsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(os.path.realpath(temporary.name))
        own = LoadedModule(MODULE_FOLDER, {"skills": {"hidden": ["program-old", COSTLIER]}})
        cls.wiring = wire_temporary_profile(cls.root, BRAND, [LoadedModule(BAKERY), own])
        cls.wired = cls.wiring.wired_folder
        write_json(cls.wired / "plugins" / "installed_plugins.json", {"plugins": {"recipes@market": [{}]}})
        write_json(cls.wired / "plugins" / "synced" / "bucket" / "menus" / ".claude-plugin" / "plugin.json", {"name": "menus"})
        write_text(cls.wiring.home / ".claude" / "skills" / "own-notes" / "SKILL.md", SKILL_TEXT)
        cls.shop = cls.root / "shop"
        (cls.shop / ".git").mkdir(parents=True)
        write_text(cls.shop / ".claude" / "skills" / "shop-sign" / "SKILL.md", SKILL_TEXT.replace("description", "name: paint-sign\ndescription", 1))
        write_text(cls.shop / "till" / ".claude" / "skills" / "till-count" / "SKILL.md", SKILL_TEXT)
        write_text(cls.shop / "till" / ".claude" / "commands" / "till" / "close.md", "Close it.\n")
        write_text(cls.root / ".claude" / "skills" / "beyond" / "SKILL.md", SKILL_TEXT)

    def setUp(self) -> None:
        self.projects = self.wired / "projects"
        self.addCleanup(shutil.rmtree, self.projects, True)

    def write_session(self, name: str, sizes: Mapping[str, str], written_at: int = 100) -> None:
        """Write a transcript whose agent sees the skills with the descriptions given, in the shop's folder `till`, and which was last written at a time."""
        content = "\n".join(f"- {skill}: {description}" for skill, description in sizes.items())
        attachment = {"type": "skill_listing", "names": list(sizes), "content": content, "isInitial": True}
        entries = [{"type": "attachment", "cwd": str(self.shop / "till"), "attachment": attachment}] if sizes else [{"type": "user"}]
        path = self.projects / "-shop-till" / f"{name}.jsonl"
        write_text(path, "".join(f"{json.dumps(entry)}\n" for entry in entries))
        os.utime(path, (written_at, written_at))

    def run_script(self, session_id: Optional[str] = None, by_wired_folder: bool = False) -> Tuple[int, str, str]:
        """Run the script for the profile, or for its wired folder, and give its exit code, what it printed, and its lines on standard error."""
        environ = {"HOME": str(self.wiring.home), "PATH": "", ENGINE_ROOT_VARIABLE: str(self.wiring.engine), **({SESSION_ID_VARIABLE: session_id} if session_id else {})}
        session = ["--wired", str(self.wired)] if by_wired_folder else ["--profile", str(self.wiring.profile), "--brand", BRAND]
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = main([*session, str(MODULE_FOLDER), "agent-skills"], environ, str(self.wiring.engine), str(self.root))
        return code, output.getvalue(), errors.getvalue()

    def listed(self, output: str) -> List[str]:
        """Read the list for the option, the last line that the script printed."""
        return json.loads(output.strip().splitlines()[-1])

    def test_only_the_skills_of_the_program_and_the_account_are_listed_after_the_hidden_ones_the_largest_first(self) -> None:
        foreign = [*BAKERY_SKILLS, "recipes:scones", "menus:lunch", "own-notes", "shop-sign", "paint-sign", "till-count", "till:close"]
        kept = {"small": "s", "account:pages": "Longer than the small one,\nover two lines.", "beyond": "Middle size."}
        self.write_session("sess1", {**dict.fromkeys(foreign, "Foreign."), **kept})
        for by_wired_folder in (False, True):
            with self.subTest(by_wired_folder=by_wired_folder):
                code, output, errors = self.run_script(by_wired_folder=by_wired_folder)
                self.assertEqual((code, errors), (0, ""))
                self.assertEqual(self.listed(output), ["program-old", "account:pages", "beyond", "small"])
                sizes = [f"  {name}: {len(f'- {name}: {kept[name]}')} characters" for name in ("account:pages", "beyond", "small")]
                self.assertEqual(output.splitlines()[1 : len(sizes) + 1], sizes)

    def test_a_skill_that_costs_more_when_hidden_is_named_and_never_in_the_list(self) -> None:
        self.write_session("sess1", {"bundled": "B", COSTLIER: "C"})
        _code, output, _errors = self.run_script()
        self.assertEqual(self.listed(output), ["program-old", "bundled"])
        self.assertEqual(len([line for line in output.splitlines() if COSTLIER in line and "costs more" in line]), 1)

    def test_a_name_that_is_hidden_already_and_still_in_the_listing_is_in_the_list_once(self) -> None:
        self.write_session("sess1", {"program-old": "Old."})
        self.assertEqual(self.listed(self.run_script()[1]), ["program-old"])

    def test_the_present_session_wins_over_the_latest_one_and_a_session_with_no_listing_is_passed_over(self) -> None:
        self.write_session("present", {"seen-now": "N"}, written_at=100)
        self.write_session("latest", {"seen-last": "L"}, written_at=200)
        self.write_session("empty", {}, written_at=300)
        self.assertEqual(self.listed(self.run_script(session_id="present")[1]), ["program-old", "seen-now"])
        for session_id in (None, "empty", "of-another-profile"):
            with self.subTest(session_id=session_id):
                self.assertEqual(self.listed(self.run_script(session_id=session_id)[1]), ["program-old", "seen-last"])

    def test_with_no_transcript_or_none_with_a_listing_one_line_says_what_to_do(self) -> None:
        expected = (FAILURE_EXIT_CODE, "", f"{SCRIPT.SCRIPT_NAME}: {SCRIPT.NO_LISTING_TEXT}\n")
        self.assertEqual(self.run_script(), expected)
        self.write_session("empty", {})
        self.assertEqual(self.run_script(), expected)


if __name__ == "__main__":
    unittest.main()
