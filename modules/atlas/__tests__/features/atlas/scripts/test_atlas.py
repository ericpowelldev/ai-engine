"""Tests of the atlas module: a wiring run of a temporary profile that loads it and the agent module of a brand, on a temporary engine root and a temporary home; an atlas created through the entry script as the agent creates it; and each action of the atlas script."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional, Tuple
from unittest import mock

from baseline.features.modules.module_code import import_module_file
from baseline.__tests__.engine_test_helpers import WIRING_ENGINE_PARTS, LoadedModule, agent_module_folder, stock_brand, wire_temporary_profile, write_json
from baseline.file_names import (
    INHERITED_MODULES_MARK,
    KNOWN_PROFILES_FILE_NAME,
    LOCAL_FOLDER_NAME,
    MODULE_FILE_NAME,
    PROFILE_CONFIGURATION_KEY,
    PROFILE_FILE_NAME,
    PROFILE_LOAD_ORDER_KEY,
    PROFILE_MODULES_KEY,
    PROJECT_MODULE_FOLDER_NAME,
    PROJECT_PROFILE_FOLDER_NAME,
    TEMPLATES_FOLDER_NAME,
)
from baseline.features.issues.issues import Issues
from baseline.features.launching.variables import BRAND_VARIABLE, ENGINE_ROOT_VARIABLE, MODULE_FOLDER_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.features.profiles.profile_file import resolve_path
from baseline.features.profiles.resolve import resolve_profile_folder
from lib.documents.skill_item import read_skill
from lib.names.names import real_path
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME

MODULE_FOLDER = Path(__file__).resolve().parents[4]
atlas = import_module_file(MODULE_FOLDER / "features" / "atlas" / "scripts" / "atlas.py")

# CONSTANTS ---------------------------------------------------------------- #

BRAND = stock_brand()
FIXTURE_TOOLING = MODULE_FOLDER / "__fixtures__" / "features" / "atlas" / "bakery"
DEFAULTS = json.loads((MODULE_FOLDER / MODULE_FILE_NAME).read_text(encoding="utf-8"))["options"]
TIMEOUT_SECONDS = 60
ATLAS_NAME = "shop-atlas"
PROJECT = "The shop"
SKILLS = ("create-atlas", "atlas-tasks", "atlas-log", "atlas-map")
LOG_ENTRY = re.compile(r"^- \d{4}-\d{2}-\d{2} \d{2}:\d{2} ", re.MULTILINE)

# HELPERS ---------------------------------------------------------------- #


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
        modules = [LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND))]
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
        """Give the environment of the atlas script in a session of the wired profile, with the temporary home and engine root, started for this module's folder."""
        return {
            MODULE_FOLDER_VARIABLE: str(MODULE_FOLDER),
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
        code, _out, err = self.act("create", "--folder", str(self.atlas), "--name", ATLAS_NAME, "--project", PROJECT, *extra)
        self.assertEqual(code, 0, err)

    def set_atlas_profile(self, records: dict, modules: Optional[dict] = None) -> None:
        """Set the map of the atlas's own profile, and the modules it names and lists after the inherited ones."""
        profile = self.atlas / PROJECT_PROFILE_FOLDER_NAME
        self.write_atlas_profile(profile, {"project": PROJECT, "records": records}, modules or {})

    def write_atlas_profile(self, profile: Path, options: dict, modules: dict) -> None:
        """Write an atlas's profile file, with this module named and configured."""
        parts = {PROFILE_MODULES_KEY: {"engine-atlas": str(MODULE_FOLDER), **modules}, PROFILE_CONFIGURATION_KEY: {"engine-atlas": {"options": options}}}
        if modules:
            parts[PROFILE_LOAD_ORDER_KEY] = [INHERITED_MODULES_MARK, *modules]
        write_json(profile / PROFILE_FILE_NAME, {"name": ATLAS_NAME, **parts})

    def known_paths(self) -> List[str]:
        """List the folders of the temporary engine's known profiles."""
        known = self.engine / LOCAL_FOLDER_NAME / KNOWN_PROFILES_FILE_NAME
        return [entry["path"] for entry in read_json(known)["profiles"]] if known.exists() else []

    def folder_names(self, parent: Path) -> List[str]:
        """List the names of the folders in a folder."""
        return sorted(item.name for item in parent.iterdir() if item.is_dir())

    # The Wiring //

    def test_a_wiring_run_has_no_issue_and_each_skill_can_be_read(self) -> None:
        self.assertEqual(self.wiring.issues.as_dicts(), [])
        for skill in SKILLS:
            fields, problems = read_skill(MODULE_FOLDER / "content" / "skills" / skill)
            self.assertEqual(problems, [], skill)
            self.assertIsNotNone(fields, skill)

    def test_creating_through_the_entry_script_writes_the_atlas_in_the_given_folder_with_no_module(self) -> None:
        entry_script = self.engine / ENTRY_SCRIPT_FILE_NAME
        line = shlex.join([sys.executable, str(entry_script), "run", str(MODULE_FOLDER), "atlas", "create", "--folder", str(self.atlas), "--name", ATLAS_NAME, "--project", PROJECT])
        result = self.run_line(line)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(os.listdir(self.projects), [ATLAS_NAME])
        profile = self.atlas / PROJECT_PROFILE_FOLDER_NAME
        self.assertEqual(read_json(profile / PROFILE_FILE_NAME)["name"], ATLAS_NAME)
        written = read_json(profile / PROFILE_FILE_NAME)
        ((name, path),) = written[PROFILE_MODULES_KEY].items()
        self.assertEqual(written[PROFILE_CONFIGURATION_KEY], {name: {"options": {"project": PROJECT}}})
        self.assertNotIn(PROFILE_LOAD_ORDER_KEY, written)
        self.assertEqual(real_path(resolve_path(path, str(profile), str(self.home), str(self.engine))), real_path(MODULE_FOLDER))
        self.assertEqual(os.listdir(profile), [PROFILE_FILE_NAME])
        self.assertFalse((self.atlas / PROJECT_MODULE_FOLDER_NAME).exists())
        self.assertEqual(self.known_paths(), [str(profile)])
        records = DEFAULTS["records"]
        files = [records[type_name]["path"] for type_name in atlas.FILE_TEMPLATE_NAMES]
        for name in (*atlas.ROOT_TEMPLATE_NAMES, f"{records['tasks']['path']}/{atlas.TASK_BOARD_NAME}", *files):
            self.assertTrue((self.atlas / name).is_file(), name)
        for name in [entry["path"] for type_name, entry in records.items() if type_name not in atlas.FILE_TEMPLATE_NAMES]:
            self.assertTrue((self.atlas / name).is_dir(), name)
        readme = (self.atlas / atlas.README_NAME).read_text(encoding="utf-8")
        self.assertIn(PROJECT, readme)
        for type_name, entry in records.items():
            self.assertRegex(readme, rf"\| {type_name} \| `{re.escape(entry['path'])}` \| \S")
        code, out, err = self.on_atlas("show")
        self.assertEqual(code, 0, err)
        self.assertIn(f"Project: {PROJECT}", out)

    def test_creating_with_a_module_introduces_it_in_the_load_order_of_the_atlas_profile(self) -> None:
        self.create("--module")
        profile = self.atlas / PROJECT_PROFILE_FOLDER_NAME
        self.assertEqual(read_json(self.atlas / PROJECT_MODULE_FOLDER_NAME / MODULE_FILE_NAME)["name"], ATLAS_NAME)
        written = read_json(profile / PROFILE_FILE_NAME)
        inherited, own = written[PROFILE_LOAD_ORDER_KEY]
        self.assertEqual(inherited, INHERITED_MODULES_MARK)
        self.assertEqual(written[PROFILE_MODULES_KEY][own], f"../{PROJECT_MODULE_FOLDER_NAME}")
        resolved = resolve_profile_folder(str(self.profile), str(profile), str(self.engine), str(self.home), Issues(), environ={})
        self.assertIn(ATLAS_NAME, [module.label for module in resolved.modules])

    def test_creating_without_the_folder_the_name_or_the_project_fails_and_names_it(self) -> None:
        given = {"--folder": str(self.atlas), "--name": ATLAS_NAME, "--project": PROJECT}
        for missing in given:
            with self.subTest(missing=missing):
                argv = ["create", *[word for option, value in given.items() if option != missing for word in (option, value)]]
                err = io.StringIO()
                with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as raised:
                    atlas.main(argv, self.environment())
                self.assertNotEqual(raised.exception.code, 0)
                self.assertRegex(err.getvalue(), rf"required:.*{re.escape(missing)}")
                self.assertFalse(self.atlas.exists())

    def test_creating_refuses_a_folder_with_files_a_missing_parent_and_an_empty_project(self) -> None:
        full = self.projects / "full"
        full.mkdir()
        (full / "notes.md").write_text("kept", encoding="utf-8")
        code, _out, _err = self.act("create", "--folder", str(full), "--name", ATLAS_NAME, "--project", PROJECT)
        self.assertEqual(code, atlas.REFUSAL_EXIT_CODE)
        self.assertEqual(os.listdir(full), ["notes.md"])
        orphan = self.projects / "missing" / ATLAS_NAME
        code, _out, _err = self.act("create", "--folder", str(orphan), "--name", ATLAS_NAME, "--project", PROJECT)
        self.assertEqual(code, atlas.REFUSAL_EXIT_CODE)
        self.assertFalse((self.projects / "missing").exists())
        code, _out, _err = self.act("create", "--folder", str(self.atlas), "--name", ATLAS_NAME, "--project", "  ")
        self.assertEqual(code, atlas.REFUSAL_EXIT_CODE)
        self.assertFalse(self.atlas.exists())

    def test_two_atlases_with_one_name_in_any_form_are_both_created(self) -> None:
        label = "The Shop Atlas"
        first, second = self.projects / "first", self.projects / "second"
        second.mkdir()
        for folder in (first, second):
            code, _out, err = self.act("create", "--folder", str(folder), "--name", label, "--project", PROJECT)
            self.assertEqual(code, 0, err)
            self.assertEqual(read_json(folder / PROJECT_PROFILE_FOLDER_NAME / PROFILE_FILE_NAME)["name"], label)
        self.assertCountEqual(self.known_paths(), [str(first / PROJECT_PROFILE_FOLDER_NAME), str(second / PROJECT_PROFILE_FOLDER_NAME)])
        self.assertEqual(self.folder_names(self.projects), ["first", "second"])

    # Tasks, Log, And Status //

    def test_tasks_are_added_moved_and_given_a_status_with_the_task_board_kept_current(self) -> None:
        self.create()
        first, second = DEFAULTS["statuses"][0], DEFAULTS["statuses"][1]
        self.assertEqual(self.on_atlas("task", "add", "bake-bread", "--goal", "Fresh bread")[0], 0)
        self.assertEqual(self.on_atlas("task", "add", "launch", "--epic")[0], 0)
        self.assertEqual(self.on_atlas("task", "add", "open-the-doors", "--in", "2")[0], 0)
        work = self.atlas / DEFAULTS["records"]["tasks"]["path"]
        self.assertEqual(self.folder_names(work), ["1 bake-bread", "2 launch"])
        self.assertIn(f"- **Status:** {first}", (work / "1 bake-bread" / atlas.CARD_NAME).read_text(encoding="utf-8"))
        code, out, _err = self.on_atlas("task", "move", "1", "--to", "2")
        self.assertEqual(code, 0)
        self.assertIn("2 launch/2 bake-bread", out)
        self.assertEqual(self.on_atlas("status", "2/1", second)[0], 0)
        board = (work / atlas.TASK_BOARD_NAME).read_text(encoding="utf-8")
        self.assertIn(f"  - 1 open-the-doors: {second}", board)
        self.assertIn("- 2/2 bake-bread", board.split("## All tasks")[0])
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
        self.assertEqual(self.folder_names(self.atlas / DEFAULTS["records"]["tasks"]["path"]), [])

    def test_the_log_appends_dated_entries_and_refuses_an_empty_one(self) -> None:
        self.create()
        self.assertEqual(self.on_atlas("log", "Chose rye.")[0], 0)
        self.assertEqual(self.on_atlas("log", "Ovens are slow.\nOrder a new one.")[0], 0)
        text = (self.atlas / DEFAULTS["records"]["log"]["path"]).read_text(encoding="utf-8")
        self.assertEqual(len(LOG_ENTRY.findall(text)), 2)
        self.assertIn("Ovens are slow.\n  Order a new one.", text)
        self.assertEqual(self.on_atlas("log", "  ")[0], atlas.REFUSAL_EXIT_CODE)

    # The Map //

    def test_the_map_of_the_atlas_profile_sends_an_outside_type_to_the_tooling_of_a_module_it_loads(self) -> None:
        self.create()
        outside = {"store": "outside", "where": "The shop's board", "form": "One card per task", "tooling": {"module": str(FIXTURE_TOOLING), "script": "drive"}}
        self.set_atlas_profile({"tasks": outside}, {"bakery": str(FIXTURE_TOOLING)})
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
        self.set_atlas_profile({"tasks": outside}, {"bakery": "../tools/bakery"})
        code, out, err = self.on_atlas("show")
        self.assertEqual(code, 0, err + out)
        self.assertIn("Board: 4 cards open", out)

    def test_a_tooling_that_does_not_start_is_reported_with_the_problems_code(self) -> None:
        self.create()
        outside = {"store": "outside", "where": "The shop's board", "form": "One card per task", "tooling": {"module": str(FIXTURE_TOOLING), "script": "drive"}}
        self.set_atlas_profile({"tasks": outside}, {"bakery": str(FIXTURE_TOOLING)})
        with mock.patch.object(atlas, "run_within", side_effect=PermissionError("not executable")):
            code, out, _err = self.on_atlas("show")
        self.assertEqual(code, atlas.PROBLEMS_EXIT_CODE)
        self.assertIn("did not start: not executable", out)

    def test_a_tooling_written_as_a_text_is_refused(self) -> None:
        self.create()
        self.set_atlas_profile({"tasks": {"store": "outside", "where": "A board", "form": "Cards", "tooling": "bakery/drive"}})
        code, out, _err = self.on_atlas("verify")
        self.assertEqual(code, atlas.PROBLEMS_EXIT_CODE)
        self.assertIn("not written as", out)

    def test_a_profile_whose_atlas_entry_names_no_project_is_no_atlas(self) -> None:
        self.create()
        self.write_atlas_profile(self.atlas / PROJECT_PROFILE_FOLDER_NAME, {}, {})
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
        self.assertIn("holds no module.json", out)

    def test_verify_reports_a_local_place_that_no_table_of_the_readme_names(self) -> None:
        self.create()
        self.set_atlas_profile({"notes": {"path": "jottings"}})
        readme = self.atlas / atlas.README_NAME
        text = readme.read_text(encoding="utf-8")
        readme.write_text(f"{text}\nThe notes are in `jottings`.\n", encoding="utf-8")
        code, out, _err = self.on_atlas("verify")
        self.assertEqual(code, atlas.PROBLEMS_EXIT_CODE)
        self.assertIn("does not name jottings", out)
        readme.write_text(f"{text}\n| notes | `jottings/` | Notes |\n", encoding="utf-8")
        self.assertEqual(self.on_atlas("verify")[0], 0)

    def test_verify_reports_a_missing_handoff_only_while_the_map_keeps_it_in_the_atlas(self) -> None:
        self.create()
        handoff = self.atlas / DEFAULTS["records"]["handoff"]["path"]
        handoff.unlink()
        code, out, _err = self.on_atlas("verify")
        self.assertEqual(code, atlas.PROBLEMS_EXIT_CODE)
        self.assertIn(f"the handoff file {handoff.name} is missing", out)
        self.set_atlas_profile({"handoff": {"store": "outside", "where": "the shop's board", "form": "one card"}})
        self.assertNotIn(handoff.name, self.on_atlas("verify")[1])

    def test_verify_finds_a_sound_atlas_and_then_a_stray_folder_and_a_stale_task_board(self) -> None:
        self.create()
        work = self.atlas / DEFAULTS["records"]["tasks"]["path"]
        self.on_atlas("task", "add", "bake")
        code, out, _err = self.on_atlas("verify")
        self.assertEqual((code, out.strip()), (0, "The atlas is sound."))
        (work / "loose").mkdir()
        shutil.copytree(work / "1 bake", work / "1 again")
        shutil.copytree(work / "1 bake", work / "2 Bake_Bread")
        code, out, _err = self.on_atlas("verify")
        self.assertEqual(code, atlas.PROBLEMS_EXIT_CODE)
        self.assertIn("loose: a folder of tasks", out)
        self.assertIn("2 Bake_Bread: the name of a task folder is not in its form", out)
        self.assertIn("the number 1 is already used", out)
        self.assertIn("out of date", out)

    # Where The Script Works //

    def test_an_action_without_the_atlas_flag_works_in_the_atlas_and_is_refused_in_a_subfolder(self) -> None:
        self.create()
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.atlas)
        code, out, err = self.act("show")
        self.assertEqual(code, 0, err)
        self.assertIn(f"Project: {PROJECT}", out)
        os.chdir(self.atlas / DEFAULTS["records"]["tasks"]["path"])
        self.assertEqual(self.act("show")[0], atlas.REFUSAL_EXIT_CODE)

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
