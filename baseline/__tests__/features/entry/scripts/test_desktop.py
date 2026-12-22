"""Tests of the script that prints the desktop-app lines: given from the launch facts, and written nowhere."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path
from typing import Dict

from baseline.__tests__.features.launching.launching_test_case import LaunchingTestCase
from baseline.file_names import LAUNCH_FACTS_PATH
from baseline.features.entry.scripts import desktop as desktop_script
from baseline.features.entry.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE
from baseline.features.wired_folder.location import wired_folder_of

# CORE - DESKTOP SCRIPT TESTS ---------------------------------------------------------------- #


class TestDesktopScript(LaunchingTestCase):
    """The script, in a temporary engine root and a temporary home."""

    def wired(self, profile_name: str, facts) -> Path:
        """Make a profile named in its file, with launch facts in its wired folder when some are given, and give the profile folder."""
        profile = self.base / "profiles" / profile_name
        folder = wired_folder_of(profile, "brandx")
        (folder / LAUNCH_FACTS_PATH).parent.mkdir(parents=True)
        (profile / "profile.json").write_text(json.dumps({"name": profile_name}))
        if facts is not None:
            (folder / LAUNCH_FACTS_PATH).write_text(json.dumps(facts))
        return profile

    @property
    def environ(self) -> Dict[str, str]:
        """The environment of the temporary home."""
        return {"HOME": str(self.home), "USERPROFILE": str(self.home)}

    def everything(self) -> Dict[Path, bytes]:
        """Give every file under the temporary root with its bytes."""
        return {path: path.read_bytes() for path in self.base.rglob("*") if path.is_file()}

    def test_the_script_prints_the_lines_and_writes_nothing(self) -> None:
        facts = {"program": "brandx-agent", "config_folder_variable": "BRANDX_HOME", "desktop": {"variable": "BRANDX_APP_HOME"}}
        profile = self.wired("bakery", facts)
        before = self.everything()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            done = desktop_script.main(["--profile", str(profile), "--brand", "brandx"], str(self.root), self.environ)
        self.assertEqual(done, 0)
        self.assertIn(str(wired_folder_of(profile, "brandx")), output.getvalue())
        self.assertEqual(self.everything(), before)
        self.assertFalse((self.root / ".local").exists())

    def test_the_script_refuses_an_unwired_profile(self) -> None:
        profile = self.wired("bakery", None)
        with contextlib.redirect_stderr(io.StringIO()):
            done = desktop_script.main(["--profile", str(profile), "--brand", "brandx"], str(self.root), self.environ)
        self.assertEqual(done, FAILURE_EXIT_CODE)

    def test_the_script_fails_when_the_home_folder_is_not_known(self) -> None:
        profile = self.wired("bakery", None)
        with contextlib.redirect_stderr(io.StringIO()):
            done = desktop_script.main(["--profile", str(profile), "--brand", "brandx"], str(self.root), {})
        self.assertEqual(done, FAILURE_EXIT_CODE)

    def test_an_abbreviated_option_is_refused_and_the_usage_names_the_entry_script(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as refused:
            desktop_script.parse_arguments(["--prof", "x", "--brand", "b"])
        self.assertEqual(refused.exception.code, USAGE_EXIT_CODE)
        self.assertTrue(stderr.getvalue().startswith(f"usage: engine.py {desktop_script.SCRIPT_NAME}"))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
