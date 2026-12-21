"""End-to-end test of the core through one brand's wiring, in a temporary engine root and a temporary home, with only a fake agent program and the tools the entry script needs on the path: create a profile, add a module, wire, launch, pick up a project's profile, and unwire everything."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, files_under, link_engine_parts, stock_brand, write_program
from baseline.connectors.wiring_load import PHASE_HAND, load_wiring
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    ENGINE_BIN_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    LIB_FOLDER_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    MODULES_FOLDER_NAME,
    PLACES_FILE_NAME,
    PROFILE_FILE_NAME,
    PROFILES_FOLDER_NAME,
    PROJECT_PROFILE_FOLDER_NAME,
    TEMPLATES_FOLDER_NAME,
    WIRING_LOG_FILE_NAME,
)
from baseline.issues.issues import Issues
from baseline.launching.path_entry import Machine, machine_platform, startup_file_for
from baseline.launching.variables import PROJECT_PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.profiles.known import list_known_profiles
from baseline.profiles.resolve import resolve_profile_folder
from baseline.wired_folder.location import wired_folder_of
from baseline.wired_folder.log import read_log
from baseline.wired_folder.places import read_places
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

BRAND = stock_brand()
PROFILE_NAME = "bakery"
PROJECT_NAME = "shop"
AGENT_MODULE = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / f"agent-{BRAND}"
FIXTURE_MODULE = Path(__file__).resolve().parents[1] / "__fixtures__" / "core" / "kitchen"
LINKED_PARTS = (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, TEMPLATES_FOLDER_NAME, MODULES_FOLDER_NAME, PROFILES_FOLDER_NAME, ENGINE_VERSION_FILE_NAME)
# The programs that the entry script and a launcher call, besides Python.
SHELL_TOOLS = ("bash", "dirname", "tr")
STARTUP_TEXT_BEFORE = "# a line of the architect's own\nexport GREETING=hello\n"
PROCEDURE_NAME = "close-till"
PIECE_NAME = "bread"
TIMEOUT_SECONDS = 60

# A fake agent: writes its environment as JSON to the file named by its first argument.
FAKE_AGENT = '#!{python}\nimport json, os, sys\nopen(sys.argv[1], "w").write(json.dumps(dict(os.environ)))\n'
PYTHON_WRAPPER = '#!/bin/sh\nexec "{python}" "$@"\n'

# HELPERS ---------------------------------------------------------------- #


def agent_wiring_files(*names: str) -> List[object]:
    """Import files of the brand's wiring of the agent module as the loader imports its connectors file, so that their relative imports work, writing no bytecode into the module's folder."""
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        wirings = load_wiring([SimpleNamespace(name=AGENT_MODULE.name, folder=str(AGENT_MODULE))], BRAND, Issues())
        package = wirings[0].connectors[PHASE_HAND][0].function.__module__.rpartition(".")[0]
        return [importlib.import_module(f"{package}.{name}") for name in names]
    finally:
        sys.dont_write_bytecode = writes_bytecode


# VARIABLES ---------------------------------------------------------------- #

LAUNCH_FACTS, PROCEDURE_FILES, ALWAYS_ON_FILE, ON_DEMAND_FILES, SETTINGS_FILE = agent_wiring_files(
    "launch_facts", "procedure_files", "always_on_file", "on_demand_files", "settings_file"
)

# CORE - END-TO-END WIRING TESTS ---------------------------------------------------------------- #


class CoreWiringTest(unittest.TestCase):
    """The whole flow runs once, through the entry script and a launcher in subprocesses, and each test checks one part of what it left."""

    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.base = Path(os.path.realpath(temporary.name))
        cls.make_machine()
        cls.make_engine()
        cls.profile = cls.base / "profiles" / PROFILE_NAME
        cls.project = cls.base / "projects" / PROJECT_NAME
        cls.project_profile = cls.project / PROJECT_PROFILE_FOLDER_NAME
        cls.run_flow()

    # Setup //

    @classmethod
    def make_machine(cls) -> None:
        """Make the temporary home with its startup file, and the folder of programs that is the whole path: the fake agent, Python, and the shell tools."""
        cls.home = cls.base / "home"
        cls.programs = cls.base / "programs"
        for folder in (cls.home, cls.programs):
            folder.mkdir()
        machine = Machine(machine_platform(platform.system()), cls.home, "/bin/zsh", None)
        cls.startup_file = startup_file_for(machine)
        cls.startup_file.write_text(STARTUP_TEXT_BEFORE, encoding="utf-8")
        write_program(cls.programs / LAUNCH_FACTS.PROGRAM, FAKE_AGENT.format(python=sys.executable))
        write_program(cls.programs / "python3", PYTHON_WRAPPER.format(python=sys.executable))
        for tool in SHELL_TOOLS:
            (cls.programs / tool).symlink_to(shutil.which(tool))
        cls.environment = {"HOME": str(cls.home), "PATH": str(cls.programs), "SHELL": "/bin/zsh", "PYTHONDONTWRITEBYTECODE": "1"}

    @classmethod
    def make_engine(cls) -> None:
        """Make the temporary engine root: links to the real parts, and its own `.local/`."""
        cls.engine = link_engine_parts(cls.base / "engine", LINKED_PARTS)
        cls.entry_script = cls.engine / "baseline" / "scripts" / "run.sh"
        cls.bin_folder = cls.engine / LOCAL_FOLDER_NAME / ENGINE_BIN_FOLDER_NAME
        cls.check_engine_root_stays_temporary()

    @classmethod
    def check_engine_root_stays_temporary(cls) -> None:
        """Stop before the flow unless the engine's code, imported from the temporary root in a folder outside the real root, names that root as the engine's root."""
        command = [sys.executable, "-c", "from baseline.file_names import ENGINE_ROOT; print(ENGINE_ROOT)"]
        finished = subprocess.run(command, cwd=str(cls.base), env={**cls.environment, "PYTHONPATH": str(cls.engine)}, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
        if finished.stdout.strip() != str(cls.engine):
            raise AssertionError(f"the engine's root is not the temporary one: {finished.stdout.strip()!r} {finished.stderr}")

    @classmethod
    def run_words(cls, *words: str, cwd: Optional[Path] = None) -> subprocess.CompletedProcess:
        """Run the temporary engine's entry script with words, in the temporary environment."""
        return subprocess.run(["bash", str(cls.entry_script), *words], cwd=str(cwd or cls.base), env=cls.environment, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)

    @classmethod
    def launch(cls, cwd: Path, output_name: str) -> Dict[str, object]:
        """Start the profile's launcher by its own call in a folder, and give its exit code, its stderr, and the environment that the fake agent received."""
        output = cls.base / output_name
        finished = subprocess.run([str(cls.bin_folder / cls.launcher_name), str(output)], cwd=str(cwd), env=cls.environment, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
        seen = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {}
        return {"code": finished.returncode, "stderr": finished.stderr, "environment": seen}

    # Flow //

    @classmethod
    def run_flow(cls) -> None:
        """Create, add the module, wire, launch with and without a known project's profile, and unwire everything, noting what each step left."""
        cls.profile.parent.mkdir()
        cls.created =cls.run_words("create-profile", "--folder", str(cls.profile), "--brand", BRAND)
        if cls.created.returncode:
            raise AssertionError(f"the profile was not created: {cls.created.stderr}")
        cls.launcher_name = f"{BRAND}-{PROFILE_NAME}"
        cls.startup_after_create = cls.startup_file.read_text(encoding="utf-8")
        cls.launchers_after_create = sorted(path.name for path in cls.bin_folder.iterdir()) if cls.bin_folder.is_dir() else []
        cls.known_after_create = [(known.name, known.path) for known in list_known_profiles(cls.engine)[0]]

        shutil.copytree(FIXTURE_MODULE, cls.base / "modules" / FIXTURE_MODULE.name)
        local_order = cls.profile / LOCAL_FOLDER_NAME / LOAD_ORDER_FILE_NAME
        local_order.write_text(json.dumps({"modules": [{"path": f"../../../modules/{FIXTURE_MODULE.name}"}]}), encoding="utf-8")
        cls.wired = cls.run_words("wire", "--profile", str(cls.profile), "--brand", BRAND)
        cls.wired_folder = wired_folder_of(cls.profile, BRAND, PROFILE_NAME)
        cls.wired_files = files_under(cls.wired_folder)
        cls.wired_texts = {path: (cls.wired_folder / path).read_text(encoding="utf-8") for path in cls.wired_files}
        cls.log = read_log(cls.wired_folder / WIRING_LOG_FILE_NAME)
        cls.places = read_places(cls.wired_folder)

        cls.launched = cls.launch(cls.base, "launched.json")
        cls.project_profile.mkdir(parents=True)
        (cls.project_profile / PROFILE_FILE_NAME).write_text(json.dumps({"name": PROJECT_NAME}), encoding="utf-8")
        cls.launched_unknown_project = cls.launch(cls.project, "unknown-project.json")
        cls.registered = cls.run_words("register", str(cls.project_profile))
        cls.known_after_register = [(known.name, known.path) for known in list_known_profiles(cls.engine)[0]]
        cls.launched_known_project = cls.launch(cls.project, "known-project.json")
        cls.project_files = files_under(cls.project)

        cls.unwired = cls.run_words("unwire", "--all")

    # Tests //

    def test_the_create_call_succeeds_and_names_the_launcher(self) -> None:
        self.assertEqual((0, ""), (self.created.returncode, self.created.stderr))
        self.assertIn(self.launcher_name, self.created.stdout)

    def test_the_engines_ignore_file_keeps_the_engines_local_folder_out_of_version_control(self) -> None:
        lines = [line.strip() for line in (ENGINE_SOURCE_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()]
        self.assertIn(f"{LOCAL_FOLDER_NAME}/", lines)

    def test_the_created_profile_is_known(self) -> None:
        self.assertEqual([(PROFILE_NAME, str(self.profile))], self.known_after_create)

    def test_the_launcher_is_written_and_its_folder_is_on_the_path_in_the_startup_file(self) -> None:
        self.assertEqual([self.launcher_name], self.launchers_after_create)
        self.assertTrue(self.startup_after_create.startswith(STARTUP_TEXT_BEFORE))
        self.assertIn(str(self.bin_folder), self.startup_after_create[len(STARTUP_TEXT_BEFORE):])

    def test_the_wiring_with_the_added_module_has_no_issue(self) -> None:
        self.assertEqual((0, ""), (self.wired.returncode, self.wired.stderr))
        self.assertIsNotNone(self.log)
        self.assertEqual([], self.log.issues)
        self.assertEqual((BRAND, PROFILE_NAME, None), (self.log.brand, self.log.profile, self.log.project_profile))
        self.assertEqual(set(self.log.file_paths()) | {WIRING_LOG_FILE_NAME}, set(self.wired_files))

    def test_the_procedure_is_written_and_named_by_its_start_call_in_the_texts(self) -> None:
        procedure_file = PROCEDURE_FILES.SKILL_PATH.format(name=PROCEDURE_NAME)
        start_call = PROCEDURE_FILES.SLASH_NAME.format(name=PROCEDURE_NAME)
        self.assertIn(procedure_file, self.wired_files)
        self.assertIn(start_call, self.wired_texts[ALWAYS_ON_FILE.INSTRUCTION_FILE])
        self.assertIn(start_call, self.wired_texts[ON_DEMAND_FILES.SKILL_PATH.format(name=PIECE_NAME)])
        self.assertFalse(any("{{PROCEDURE:" in text for text in self.wired_texts.values()))

    def test_the_always_on_file_holds_the_module_piece(self) -> None:
        self.assertIn("Greet each guest.", self.wired_texts[ALWAYS_ON_FILE.INSTRUCTION_FILE])

    def test_the_piece_on_demand_has_its_body_and_a_pointer_with_its_file_pattern(self) -> None:
        body = self.wired_texts[ON_DEMAND_FILES.SKILL_PATH.format(name=PIECE_NAME)]
        pointer = self.wired_texts[ON_DEMAND_FILES.RULE_PATH.format(name=PIECE_NAME)]
        self.assertIn("Bake the bread", body)
        self.assertIn("*.dough", pointer)
        self.assertIn(PIECE_NAME, pointer)

    def test_the_settings_file_holds_the_handed_entry(self) -> None:
        settings = json.loads(self.wired_texts[SETTINGS_FILE.SETTINGS_FILE])
        self.assertEqual("open", settings["env"]["KITCHEN"])

    def test_the_places_file_names_the_profile_the_engine_and_each_module(self) -> None:
        self.assertIn(PLACES_FILE_NAME, self.wired_files)
        self.assertEqual((str(self.profile), str(self.engine)), (self.places.profile_folder, self.places.engine_root))
        loaded = resolve_profile_folder(str(self.profile), None, str(self.engine), str(self.home), Issues()).modules
        self.assertEqual({module.name: module.folder for module in loaded}, self.places.module_folders)
        self.assertEqual(FIXTURE_MODULE.name, os.path.basename(loaded[-1].folder))
        self.assertIn(path_key(self.engine / MODULES_FOLDER_NAME / AGENT_MODULE.name), self.places.module_folders)

    def test_a_launch_starts_the_fake_program_with_its_configuration_folder_set_to_the_wired_folder(self) -> None:
        self.assertEqual((0, ""), (self.launched["code"], self.launched["stderr"]))
        self.assertEqual(str(self.wired_folder), self.launched["environment"][LAUNCH_FACTS.CONFIG_FOLDER_VARIABLE])

    def test_an_unknown_project_profile_is_not_used_and_one_line_names_the_call_that_adds_it(self) -> None:
        self.assertEqual(0, self.launched_unknown_project["code"])
        self.assertEqual(1, len(self.launched_unknown_project["stderr"].splitlines()))
        self.assertTrue(self.launched_unknown_project["stderr"].strip().endswith(f"register {self.project_profile}"))
        environment = self.launched_unknown_project["environment"]
        self.assertNotIn(PROJECT_PROFILE_FOLDER_VARIABLE, environment)
        self.assertEqual(str(self.wired_folder), environment[LAUNCH_FACTS.CONFIG_FOLDER_VARIABLE])

    def test_a_known_project_profile_is_laid_over_with_its_own_wired_folder_in_the_launched_profile(self) -> None:
        self.assertEqual(0, self.registered.returncode)
        self.assertIn((PROJECT_NAME, str(self.project_profile)), self.known_after_register)
        self.assertEqual((0, ""), (self.launched_known_project["code"], self.launched_known_project["stderr"]))
        environment = self.launched_known_project["environment"]
        project_wired = str(wired_folder_of(self.profile, BRAND, PROFILE_NAME, PROJECT_NAME))
        self.assertEqual(str(self.project_profile), environment[PROJECT_PROFILE_FOLDER_VARIABLE])
        self.assertEqual((project_wired, project_wired), (environment[LAUNCH_FACTS.CONFIG_FOLDER_VARIABLE], environment[WIRED_FOLDER_VARIABLE]))
        self.assertEqual([f"{PROJECT_PROFILE_FOLDER_NAME}/{PROFILE_FILE_NAME}"], self.project_files)

    def test_unwiring_everything_leaves_the_startup_file_as_it_was_and_takes_back_the_launchers_and_wired_folders(self) -> None:
        self.assertEqual(0, self.unwired.returncode, self.unwired.stdout + self.unwired.stderr)
        self.assertEqual(STARTUP_TEXT_BEFORE, self.startup_file.read_text(encoding="utf-8"))
        self.assertFalse(self.bin_folder.exists())
        self.assertEqual([], files_under(self.wired_folder.parent.parent))


if __name__ == "__main__":
    unittest.main()
