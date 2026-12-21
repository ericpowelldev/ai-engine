"""Tests of the script `wire` and of the entry script's words, in a temporary engine root and a temporary home: one wiring run per profile and brand, a dry run, a project's profile, the known profiles, and the launchers."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import unittest
from pathlib import Path
from typing import List

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, write_json
from baseline.file_names import LOAD_ORDER_FILE_NAME, LOCAL_FOLDER_NAME, PROJECT_PROFILE_FOLDER_NAME, WIRING_LOG_FILE_NAME
from baseline.launching.path_entry import PATH_KEY, bin_folder_of, load_record
from baseline.profiles.known import list_known_profiles
from baseline.scripts import wire
from baseline.scripts.__tests__.temporary_engine_case import BRAND, TemporaryEngineTestCase
from baseline.scripts.python_version import MINIMUM_PYTHON_VERSION
from baseline.scripts.script_output import START_FAILURE_EXIT_CODE
from lib.names.names import launcher_name

# CONSTANTS ---------------------------------------------------------------- #

SECOND_BRAND = "brandz"
TIMEOUT_SECONDS = 30
WORDS_LINE_START = 'script_words="'

# A module's connectors file for the second brand: it hands the launch facts of a fake program.
SECOND_BRAND_CONNECTORS = (
    "from baseline.launching.launch_facts import LAUNCH_FACTS_HANDOFF\n\n\n"
    "def hand_launch_facts(context):\n"
    "    context.handoffs.hand(LAUNCH_FACTS_HANDOFF, {\"program\": \"brandz-agent\", \"config_folder_variable\": \"BRANDZ_HOME\"})\n\n\n"
    "HAND = [hand_launch_facts]\n"
)

# HELPERS ---------------------------------------------------------------- #


def entry_words() -> List[str]:
    """Read the words that the entry script states."""
    text = (ENGINE_SOURCE_ROOT / "baseline" / "scripts" / "run.sh").read_text(encoding="utf-8")
    [line] = [line for line in text.splitlines() if line.startswith(WORDS_LINE_START)]
    return line[len(WORDS_LINE_START) :].rstrip('"').split()


def entry_value(name: str) -> str:
    """Read a value that the entry script sets in a line of its own."""
    text = (ENGINE_SOURCE_ROOT / "baseline" / "scripts" / "run.sh").read_text(encoding="utf-8")
    [line] = [line for line in text.splitlines() if line.startswith(f"{name}=")]
    return line[len(name) + 1 :]


# CORE - WIRE SCRIPT TESTS ---------------------------------------------------------------- #


class WireScriptTest(TemporaryEngineTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.profile = self.make_profile(self.base / "profiles" / "bakery", {"name": "bakery", "brands": [BRAND]})

    def wire(self, *words: str) -> tuple:
        """Run the script on the temporary machine, and give its exit code, its output lines, and its stderr."""
        output, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = wire.main(list(words), environ=dict(os.environ), engine_root=str(self.engine), machine=self.machine())
        return code, output.getvalue().splitlines(), stderr.getvalue()

    def known(self) -> List[tuple]:
        """List the known profiles as (name, path)."""
        return [(entry.name, entry.path) for entry in list_known_profiles(self.engine)[0]]

    def launcher(self, brand: str = BRAND) -> Path:
        """Give the launcher file of the profile for a brand."""
        return bin_folder_of(self.engine) / launcher_name(brand, "bakery")

    def test_a_run_wires_the_profile_prints_its_changes_and_makes_it_ready_to_launch(self) -> None:
        code, lines, stderr = self.wire("--profile", str(self.profile), "--brand", BRAND)
        wired = self.wired_folder(self.profile, "bakery")
        self.assertEqual((code, stderr), (0, ""))
        self.assertTrue((wired / WIRING_LOG_FILE_NAME).is_file())
        self.assertIn(f"wired folder: {wired}", lines)
        self.assertTrue(any(line.startswith("create ") for line in lines))
        self.assertEqual(self.known(), [("bakery", str(self.profile))])
        self.assertTrue(self.launcher().is_file())
        self.assertIn(f"launcher for {BRAND}: {launcher_name(BRAND, 'bakery')}", lines)
        self.assertTrue(load_record(self.engine)[0].get(PATH_KEY))
        self.assertTrue((self.home / ".zshrc").is_file())

    def test_a_dry_run_lists_the_changes_and_writes_nothing(self) -> None:
        code, lines, stderr = self.wire("--profile", str(self.profile), "--brand", BRAND, "--dry-run")
        self.assertEqual(code, 0)
        self.assertTrue(any(line.startswith("create ") for line in lines))
        self.assertIn("dry run", stderr)
        self.assertFalse((self.profile / LOCAL_FOLDER_NAME).exists())
        self.assertFalse((self.engine / LOCAL_FOLDER_NAME).exists())
        self.assertEqual(os.listdir(self.home), [])

    def test_a_project_profile_names_the_wired_folder_and_nothing_is_written_into_the_project(self) -> None:
        project = self.make_profile(self.base / "projects" / "shop" / PROJECT_PROFILE_FOLDER_NAME, {"name": "shop"})
        code, lines, _stderr = self.wire("--profile", str(self.profile), "--brand", BRAND, "--project-profile", str(project))
        self.assertEqual(code, 0)
        self.assertTrue((self.wired_folder(self.profile, "shop") / WIRING_LOG_FILE_NAME).is_file())
        self.assertFalse(self.wired_folder(self.profile, "bakery").exists())
        self.assertEqual(sorted(os.listdir(project)), ["profile.json"])
        self.assertEqual(self.known(), [("bakery", str(self.profile))])

    def test_wiring_one_brand_keeps_the_launcher_of_another_brand_of_the_profile(self) -> None:
        module = self.base / "modules" / "brandz-launch"
        write_json(module / "module.json", {"name": "brandz-launch"})
        (module / "wiring" / SECOND_BRAND).mkdir(parents=True)
        (module / "wiring" / SECOND_BRAND / "connectors.py").write_text(SECOND_BRAND_CONNECTORS, encoding="utf-8")
        self.make_profile(self.profile, {"name": "bakery", "brands": [BRAND, SECOND_BRAND]})
        write_json(self.profile / LOAD_ORDER_FILE_NAME, {"modules": [{"name": "brandz-launch", "path": str(module)}]})
        self.assertEqual(self.wire("--profile", str(self.profile), "--brand", SECOND_BRAND)[0], 0)
        self.assertTrue(self.launcher(SECOND_BRAND).is_file())
        self.assertFalse(self.launcher().exists())
        code, _lines, _stderr = self.wire("--profile", str(self.profile), "--brand", BRAND)
        self.assertEqual(code, 0)
        self.assertTrue(self.launcher().is_file())
        self.assertTrue(self.launcher(SECOND_BRAND).is_file())

    def test_a_folder_without_a_profile_or_a_brand_that_cannot_be_one_fails_and_writes_nothing(self) -> None:
        cases = (("no profile", self.base / "missing", BRAND), ("shared", self.profile, "shared"))
        for label, folder, brand in cases:
            with self.subTest(label):
                code, lines, stderr = self.wire("--profile", str(folder), "--brand", brand)
                self.assertEqual((code, lines), (1, []))
                self.assertTrue(stderr)
        self.assertFalse((self.engine / LOCAL_FOLDER_NAME).exists())


class EntryScriptWordsTest(TemporaryEngineTestCase):
    def run_entry(self, *words: str) -> subprocess.CompletedProcess:
        """Run the temporary engine's entry script with the temporary home and programs."""
        script = self.engine / "baseline" / "scripts" / "run.sh"
        environment = dict(os.environ, PATH=os.pathsep.join((str(self.programs), os.path.dirname(sys.executable), "/usr/bin", "/bin")))
        return subprocess.run(["bash", str(script), *words], env=environment, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)

    def test_each_word_has_its_script(self) -> None:
        scripts = ENGINE_SOURCE_ROOT / "baseline" / "scripts"
        for word in entry_words():
            with self.subTest(word=word):
                self.assertTrue((scripts / f"{word.replace('-', '_')}.py").is_file())

    def test_the_entry_script_states_the_values_of_the_python_constants(self) -> None:
        self.assertEqual(int(entry_value("start_failure_exit_code")), START_FAILURE_EXIT_CODE)
        self.assertEqual((int(entry_value("minimum_python_major")), int(entry_value("minimum_python_minor"))), MINIMUM_PYTHON_VERSION)

    def test_an_unknown_word_or_none_prints_every_word(self) -> None:
        for words in (("nope",), ()):
            with self.subTest(words=words):
                result = self.run_entry(*words)
                self.assertEqual(result.returncode, START_FAILURE_EXIT_CODE)
                listed = [line.strip() for line in result.stderr.splitlines()]
                for word in entry_words():
                    self.assertIn(word, listed)

    def test_a_known_word_runs_its_script_from_the_engine_root(self) -> None:
        result = self.run_entry("wire", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--project-profile", result.stdout)


if __name__ == "__main__":
    unittest.main()
