"""Tests of the atlas module: a wiring run of a temporary profile that loads it and the agent module of a brand, on a temporary engine root and a temporary home; an atlas created through the entry script as the agent creates it; the part for the orientation report run as a session's start runs it; and each action of the atlas script."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional, Tuple

from baseline.__tests__.engine_test_helpers import WIRING_ENGINE_PARTS, LoadedModule, agent_module_folder, files_under, stock_brand, wire_temporary_profile, write_json
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    KNOWN_PROFILES_FILE_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    MODULE_CONFIG_FILE_NAME,
    MODULE_FILE_NAME,
    PROFILE_FILE_NAME,
    PROJECT_MODULE_FOLDER_NAME,
    PROJECT_PROFILE_FOLDER_NAME,
    TEMPLATES_FOLDER_NAME,
)
from baseline.issues.issues import Issues
from baseline.launching.variables import BRAND_VARIABLE, ENGINE_ROOT_VARIABLE, ENTRY_NAME_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.profiles.profile_file import resolve_path
from baseline.profiles.resolve import resolve_profile_folder
from lib.files.python_file import load_python_file
from lib.forms.orientation_report_part import build_script_part, script_part_line
from lib.names.names import path_key, real_path

MODULE_FOLDER = Path(__file__).resolve().parents[3]
UTILS_FOLDER = MODULE_FOLDER / "utils" / "atlas"
atlas = load_python_file(UTILS_FOLDER / "atlas.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

MODULE_NAME = path_key(MODULE_FOLDER)
BRAND = stock_brand()
FIXTURE_TOOLING = MODULE_FOLDER / "__fixtures__" / "utils" / "atlas" / "bakery"
DEFAULTS = json.loads((MODULE_FOLDER / MODULE_FILE_NAME).read_text(encoding="utf-8"))["options"]
TIMEOUT_SECONDS = 60
ATLAS_NAME = "shop-atlas"
PROJECT = "The shop"
PROCEDURES = ("create-atlas", "atlas-tasks", "atlas-log", "atlas-map")
# The handed form that no loaded module of this profile reads (this module's part for the orientation report), and this module's content that no loaded module handles (its amendment).
LISTED_ISSUES = [
    {"source": "handoff orientation_report_part", "message": f"handed by {MODULE_NAME}, and no loaded module reads it"},
    {"source": "content-type amendments", "message": f"no loaded module handles it, so the content of {MODULE_NAME} is ignored"},
]
LOG_ENTRY = re.compile(r"^- \d{4}-\d{2}-\d{2} \d{2}:\d{2} ", re.MULTILINE)

# HELPERS ---------------------------------------------------------------- #


def load_connectors():
    """Load this module's connectors file of every brand, for the constants of the part it hands."""
    spec = importlib.util.spec_from_file_location("project_atlas_connectors", MODULE_FOLDER / "wiring" / "shared" / "connectors.py")
    connectors = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(connectors)
    return connectors


def read_json(path: Path) -> dict:
    """Read a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


# CORE - TESTS ---------------------------------------------------------------- #


class AtlasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(os.path.realpath(temporary.name))
        modules = [LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND), settings={"install_plugins": False})]
        wiring = wire_temporary_profile(cls.root, BRAND, modules, engine_parts=(*WIRING_ENGINE_PARTS, TEMPLATES_FOLDER_NAME))
        cls.home, cls.engine, cls.profile, cls.wiring = wiring.home, wiring.engine, wiring.profile, wiring.result

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.projects = Path(os.path.realpath(temporary.name))
        self.atlas = self.projects / ATLAS_NAME
        known = self.engine / LOCAL_FOLDER_NAME / KNOWN_PROFILES_FILE_NAME
        if known.exists():
            known.unlink()

    def environment(self) -> dict:
        """Give the environment of the atlas script in a session of the wired profile, with the temporary home and engine root, started under its entry name."""
        return {
            ENTRY_NAME_VARIABLE: MODULE_NAME,
            "HOME": str(self.home),
            "PATH": os.environ.get("PATH", ""),
            "PYTHONDONTWRITEBYTECODE": "1",
            PROFILE_FOLDER_VARIABLE: str(self.profile),
            WIRED_FOLDER_VARIABLE: str(self.wiring.wired_folder),
            ENGINE_ROOT_VARIABLE: str(self.engine),
            BRAND_VARIABLE: BRAND,
        }

    def run_line(self, line: str) -> subprocess.CompletedProcess:
        """Run a shell line as the agent runs it in a session, in the temporary projects folder."""
        return subprocess.run(["bash", "-c", line], capture_output=True, text=True, env=self.environment(), cwd=str(self.projects), timeout=TIMEOUT_SECONDS)

    def act(self, *argv: str, environ: Optional[dict] = None) -> Tuple[int, str, str]:
        """Run the atlas script in this process, and give its exit code, its output, and its error output."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = atlas.main(list(argv), self.environment() if environ is None else environ)
        return code, out.getvalue(), err.getvalue()

    def on_atlas(self, *argv: str) -> Tuple[int, str, str]:
        """Run an action on the test's atlas."""
        return self.act(*argv, "--atlas", str(self.atlas))

    def create(self, *extra: str) -> None:
        """Create the test's atlas in this process."""
        code, _out, err = self.act("create", ATLAS_NAME, "--folder", str(self.projects), "--project", PROJECT, *extra)
        self.assertEqual(code, 0, err)

    def set_atlas_profile(self, records: dict, modules: Optional[List[dict]] = None) -> None:
        """Set the map of the atlas's own profile in its entry of this module, and the modules its load order introduces."""
        profile = self.atlas / PROJECT_PROFILE_FOLDER_NAME
        entry = {"path": str(MODULE_FOLDER), "options": {"project": PROJECT, "records": records}}
        write_json(profile / LOAD_ORDER_FILE_NAME, {"modules": [entry, *(modules or [])]})

    def known_paths(self) -> List[str]:
        """List the folders of the temporary engine's known profiles."""
        known = self.engine / LOCAL_FOLDER_NAME / KNOWN_PROFILES_FILE_NAME
        return [entry["path"] for entry in read_json(known)["profiles"]] if known.exists() else []

    def folder_names(self, parent: Path) -> List[str]:
        """List the names of the folders in a folder."""
        return sorted(item.name for item in parent.iterdir() if item.is_dir())

    # The Wiring //

    def test_a_wiring_run_writes_the_procedures_with_only_the_listed_issues(self) -> None:
        self.assertCountEqual(self.wiring.issues.as_dicts(), LISTED_ISSUES)
        written = files_under(self.wiring.wired_folder)
        for procedure in PROCEDURES:
            self.assertTrue(any(f"/{procedure}/" in f"/{path}" or f"/{procedure}." in f"/{path}" for path in written), procedure)

    # Creating //

    def test_creating_through_the_entry_script_writes_the_profile_and_the_records_and_no_module(self) -> None:
        entry_script = self.engine / BASELINE_FOLDER_NAME / "scripts" / "run.sh"
        line = shlex.join([str(entry_script), "run", MODULE_NAME, "atlas", "create", ATLAS_NAME, "--folder", str(self.projects), "--project", PROJECT])
        result = self.run_line(line)
        self.assertEqual(result.returncode, 0, result.stderr)
        profile = self.atlas / PROJECT_PROFILE_FOLDER_NAME
        self.assertEqual(read_json(profile / PROFILE_FILE_NAME)["name"], ATLAS_NAME)
        entries = read_json(profile / LOAD_ORDER_FILE_NAME)["modules"]
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["options"], {"project": PROJECT})
        self.assertEqual(real_path(resolve_path(entries[0]["path"], str(profile), str(self.home), str(self.engine))), real_path(MODULE_FOLDER))
        self.assertFalse((profile / MODULE_CONFIG_FILE_NAME).exists())
        self.assertFalse((self.atlas / PROJECT_MODULE_FOLDER_NAME).exists())
        self.assertEqual(self.known_paths(), [str(profile)])
        for name in ("README.md", "AGENTS.md", "work/README.md", "notes/log.md", "notes/agent-reminders.md"):
            self.assertTrue((self.atlas / name).is_file(), name)
        for name in ("explore/research", "blueprint", "assets"):
            self.assertTrue((self.atlas / name).is_dir(), name)
        self.assertIn(PROJECT, (self.atlas / "README.md").read_text(encoding="utf-8"))
        code, out, err = self.on_atlas("show")
        self.assertEqual(code, 0, err)
        self.assertIn(f"Project: {PROJECT}", out)

    def test_the_orientation_part_prints_the_status_in_an_atlas_and_nothing_elsewhere(self) -> None:
        self.create()
        connectors = load_connectors()
        part = build_script_part(connectors.PART_NAME, MODULE_NAME, connectors.SCRIPT_NAME, connectors.SCRIPT_ARGUMENTS)
        wired = self.wiring.wired_folder
        in_atlas = self.run_line(script_part_line(self.engine, wired, part, self.atlas))
        self.assertEqual(in_atlas.returncode, 0, in_atlas.stderr)
        self.assertIn(f"Atlas: {ATLAS_NAME}", in_atlas.stdout)
        elsewhere = self.run_line(script_part_line(self.engine, wired, part, self.projects))
        self.assertEqual((elsewhere.returncode, elsewhere.stdout), (0, ""), elsewhere.stderr)

    def test_creating_with_a_module_introduces_it_in_the_load_order_of_the_atlas_profile(self) -> None:
        self.create("--module")
        profile = self.atlas / PROJECT_PROFILE_FOLDER_NAME
        self.assertEqual(read_json(self.atlas / PROJECT_MODULE_FOLDER_NAME / MODULE_FILE_NAME)["name"], ATLAS_NAME)
        self.assertEqual(read_json(profile / LOAD_ORDER_FILE_NAME)["modules"][1], {"path": f"../{PROJECT_MODULE_FOLDER_NAME}"})
        resolved = resolve_profile_folder(str(self.profile), str(profile), str(self.engine), str(self.home), Issues())
        self.assertIn(ATLAS_NAME, [module.label for module in resolved.modules])

    def test_creating_without_the_folder_flag_fails_and_names_it(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as raised:
            atlas.main(["create", ATLAS_NAME], self.environment())
        self.assertNotEqual(raised.exception.code, 0)
        self.assertRegex(err.getvalue(), r"required:.*--folder")
        self.assertFalse(self.atlas.exists())

    def test_creating_refuses_a_bad_name_a_folder_with_files_and_a_name_another_profile_has(self) -> None:
        code, _out, err = self.act("create", "Shop Atlas", "--folder", str(self.projects))
        self.assertEqual(code, atlas.REFUSAL_EXIT_CODE)
        self.assertIn("lowercase", err)
        (self.projects / "full").mkdir()
        (self.projects / "full" / "notes.md").write_text("kept", encoding="utf-8")
        code, _out, err = self.act("create", "full", "--folder", str(self.projects))
        self.assertEqual(code, atlas.REFUSAL_EXIT_CODE)
        self.assertEqual(os.listdir(self.projects / "full"), ["notes.md"])
        self.create()
        other = self.projects / "other"
        code, _out, err = self.act("create", ATLAS_NAME, "--folder", str(other))
        self.assertEqual(code, atlas.REFUSAL_EXIT_CODE)
        self.assertIn("has the name", err)
        self.assertFalse((other / ATLAS_NAME).exists())

    # Tasks, Log, And Status //

    def test_tasks_are_added_moved_and_given_a_status_with_the_generated_list_kept_current(self) -> None:
        self.create()
        first, second = DEFAULTS["statuses"][0], DEFAULTS["statuses"][1]
        self.assertEqual(self.on_atlas("task", "add", "bake-bread", "--goal", "Fresh bread")[0], 0)
        self.assertEqual(self.on_atlas("task", "add", "launch", "--epic")[0], 0)
        self.assertEqual(self.on_atlas("task", "add", "open-the-doors", "--in", "2")[0], 0)
        work = self.atlas / "work"
        self.assertEqual(self.folder_names(work), ["1 bake-bread", "2 launch"])
        self.assertIn(f"- **Status:** {first}", (work / "1 bake-bread" / "README.md").read_text(encoding="utf-8"))
        code, out, _err = self.on_atlas("task", "move", "1", "--to", "2")
        self.assertEqual(code, 0)
        self.assertIn("2 launch/2 bake-bread", out)
        self.assertEqual(self.on_atlas("status", "2/1", second)[0], 0)
        listing = (work / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"  - 1 open-the-doors: {second}", listing)
        self.assertIn("- 2/2 bake-bread", listing.split("## All tasks")[0])
        code, out, _err = self.on_atlas("show")
        self.assertIn(f"- {second}: 1", out)
        self.assertIn("Next: 2/2 bake-bread", out)

    def test_a_status_that_is_not_listed_and_a_move_into_itself_are_refused(self) -> None:
        self.create()
        self.on_atlas("task", "add", "launch", "--epic")
        self.on_atlas("task", "add", "bake", "--in", "1")
        self.assertEqual(self.on_atlas("status", "1/1", "someday")[0], atlas.REFUSAL_EXIT_CODE)
        self.assertEqual(self.on_atlas("task", "move", "1", "--to", "1")[0], atlas.REFUSAL_EXIT_CODE)
        self.assertEqual(self.on_atlas("status", "1", DEFAULTS["statuses"][0])[0], atlas.REFUSAL_EXIT_CODE)

    def test_a_task_name_in_another_form_is_refused_and_the_form_is_named(self) -> None:
        self.create()
        for form, name in (("capitals", "Bake"), ("spaces", "bake bread"), ("an underscore", "bake_bread"), ("a slash", "a/b")):
            with self.subTest(form=form):
                code, _out, err = self.on_atlas("task", "add", name)
                self.assertEqual(code, atlas.REFUSAL_EXIT_CODE)
                self.assertIn("lowercase letters and digits joined by single hyphens", err)
        self.assertEqual(self.folder_names(self.atlas / "work"), [])

    def test_the_log_appends_dated_entries_and_refuses_an_empty_one(self) -> None:
        self.create()
        self.assertEqual(self.on_atlas("log", "Chose rye.")[0], 0)
        self.assertEqual(self.on_atlas("log", "Ovens are slow.\nOrder a new one.")[0], 0)
        text = (self.atlas / "notes" / "log.md").read_text(encoding="utf-8")
        self.assertEqual(len(LOG_ENTRY.findall(text)), 2)
        self.assertIn("Ovens are slow.\n  Order a new one.", text)
        self.assertEqual(self.on_atlas("log", "  ")[0], atlas.REFUSAL_EXIT_CODE)

    # The Map //

    def test_the_map_of_the_atlas_profile_sends_an_outside_type_to_the_tooling_of_a_module_it_loads(self) -> None:
        self.create()
        outside = {"store": "outside", "where": "The shop's board", "form": "One card per task", "tooling": {"module": str(FIXTURE_TOOLING), "script": "drive"}}
        self.set_atlas_profile({"tasks": outside}, [{"path": str(FIXTURE_TOOLING)}])
        code, out, err = self.on_atlas("show")
        self.assertEqual(code, 0, err + out)
        self.assertEqual(out.strip(), "Board: 4 cards open")
        code, out, _err = self.on_atlas("task", "add", "bake")
        self.assertEqual(code, atlas.LACKS_EXIT_CODE)
        self.assertIn("lacks the action task", out)
        code, out, _err = self.on_atlas("verify")
        self.assertIn("Board: sound", out)

    def test_a_tooling_given_by_a_relative_path_is_found_from_the_atlas_profile(self) -> None:
        self.create()
        shutil.copytree(FIXTURE_TOOLING, self.atlas / "tools" / "bakery")
        outside = {"store": "outside", "where": "The shop's board", "form": "One card per task", "tooling": {"module": "../tools/bakery", "script": "drive"}}
        self.set_atlas_profile({"tasks": outside}, [{"path": "../tools/bakery"}])
        code, out, err = self.on_atlas("show")
        self.assertEqual(code, 0, err + out)
        self.assertIn("Board: 4 cards open", out)

    def test_a_tooling_written_as_a_text_is_refused(self) -> None:
        self.create()
        self.set_atlas_profile({"tasks": {"store": "outside", "where": "A board", "form": "Cards", "tooling": "bakery/drive"}})
        code, out, _err = self.on_atlas("verify")
        self.assertEqual(code, atlas.PROBLEMS_EXIT_CODE)
        self.assertIn("not written as", out)

    def test_a_profile_whose_atlas_entry_names_no_project_is_no_atlas(self) -> None:
        self.create()
        write_json(self.atlas / PROJECT_PROFILE_FOLDER_NAME / LOAD_ORDER_FILE_NAME, {"modules": [{"path": str(MODULE_FOLDER), "options": {}}]})
        self.assertEqual(self.on_atlas("show")[0], atlas.REFUSAL_EXIT_CODE)

    def test_an_outside_type_with_no_tooling_or_a_tooling_of_no_loaded_module_is_reported(self) -> None:
        self.create()
        self.set_atlas_profile({"tasks": {"store": "outside", "where": "A board", "form": "Cards", "tooling": {}}})
        code, out, _err = self.on_atlas("show")
        self.assertEqual(code, atlas.LACKS_EXIT_CODE)
        self.assertIn("names no tooling", out)
        self.set_atlas_profile({"tasks": {"store": "outside", "where": "A board", "tooling": {"module": str(self.root / "nowhere"), "script": "drive"}}})
        code, out, _err = self.on_atlas("verify")
        self.assertEqual(code, atlas.PROBLEMS_EXIT_CODE)
        self.assertIn("its form is missing", out)
        self.assertIn("names no loaded module", out)

    def test_verify_finds_a_sound_atlas_and_then_a_stray_folder_and_a_stale_list(self) -> None:
        self.create()
        self.on_atlas("task", "add", "bake")
        code, out, _err = self.on_atlas("verify")
        self.assertEqual((code, out.strip()), (0, "The atlas is sound."))
        (self.atlas / "work" / "loose").mkdir()
        shutil.copytree(self.atlas / "work" / "1 bake", self.atlas / "work" / "1 again")
        shutil.copytree(self.atlas / "work" / "1 bake", self.atlas / "work" / "2 Bake_Bread")
        code, out, _err = self.on_atlas("verify")
        self.assertEqual(code, atlas.PROBLEMS_EXIT_CODE)
        self.assertIn("loose: a folder of tasks", out)
        self.assertIn("2 Bake_Bread: the name of a task folder is not in its form", out)
        self.assertIn("the number 1 is already used", out)
        self.assertIn("out of date", out)

    # Where The Script Works //

    def test_the_script_refuses_with_no_profile_and_outside_an_atlas(self) -> None:
        environ = {key: value for key, value in self.environment().items() if key != PROFILE_FOLDER_VARIABLE}
        code, _out, err = self.act("show", "--atlas", str(self.projects), environ=environ)
        self.assertEqual(code, atlas.REFUSAL_EXIT_CODE)
        self.assertIn("no profile", err)
        code, _out, err = self.act("show", "--atlas", str(self.projects))
        self.assertEqual(code, atlas.REFUSAL_EXIT_CODE)
        self.assertIn("is not an atlas", err)


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
