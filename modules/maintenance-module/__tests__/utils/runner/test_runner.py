"""Tests of the audit runner and of wiring this module: a temporary profile that loads it, the engine's module that handles the content-type of its checks, and the engine's agent module of a brand wires on a temporary engine root and a temporary home with only the issues listed here. The module's scripts then run through the engine's entry script as the agent runs them: the audits on a module with a finding and on a clean one, the settings, the run folder, the inventory with the items of the module and of the handler of its content, and the gate. The brand and the other modules are found from the engine's modules folder, never named."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import List, Tuple

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, link_engine_parts, write_json, write_stock_profile
from baseline.connectors.wire_profile import wire_profile
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    LIB_FOLDER_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    MODULE_DATA_FOLDER_NAME,
    MODULE_FILE_NAME,
    MODULES_FOLDER_NAME,
    PROFILE_FILE_NAME,
    TEMPLATES_FOLDER_NAME,
)
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from lib.files.python_file import load_python_file
from lib.names.names import path_key
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME, run_line

MODULE_FOLDER = Path(__file__).resolve().parents[3]
RUNNER_FOLDER = MODULE_FOLDER / "utils" / "runner"

audit_runner = load_python_file(RUNNER_FOLDER / "audit_runner.py", once=True)

# CONSTANTS ---------------------------------------------------------------- #

MODULE_NAME = path_key(MODULE_FOLDER)
FIXTURES = MODULE_FOLDER / "__fixtures__" / "utils" / "runner"
ENGINE_MODULES = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME
# A brand's agent module is named `agent-<brand>`, and its wiring lives in `wiring/<brand>/`.
AGENT_PREFIX = "agent-"
SHARED_WIRING = "shared"
PLATFORM = "linux"
PROFILE_NAME = "shop"
TIMEOUT_SECONDS = 60

# HELPERS ---------------------------------------------------------------- #


def agent_module_and_brand() -> Tuple[Path, str]:
    """Find the first agent module of the engine and the brand of its wiring."""
    folder = sorted(path for path in ENGINE_MODULES.iterdir() if path.name.startswith(AGENT_PREFIX))[0]
    brand = next(path.name for path in sorted((folder / "wiring").iterdir()) if path.is_dir() and path.name != SHARED_WIRING)
    return folder, brand


def content_type_handlers() -> List[Path]:
    """Find, for each content-type whose place this module has a folder for, the engine's module that declares it."""
    places = {f"content/{name}" for name in audit_runner.content_type_folders(MODULE_FOLDER)}
    handlers = []
    for folder in sorted(path for path in ENGINE_MODULES.iterdir() if (path / MODULE_FILE_NAME).is_file()):
        declared = json.loads((folder / MODULE_FILE_NAME).read_text(encoding="utf-8")).get("content_types", [])
        if any(entry.get("path") in places for entry in declared) and folder != MODULE_FOLDER:
            handlers.append(folder)
    return handlers


# VARIABLES ---------------------------------------------------------------- #

AGENT_MODULE_FOLDER, BRAND = agent_module_and_brand()
HANDLER_FOLDERS = content_type_handlers()

# CORE - TESTS ---------------------------------------------------------------- #


class RunnerWiringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.temporary = temporary
        cls.root = Path(os.path.realpath(temporary.name))
        cls.home = cls.root / "home"
        cls.home.mkdir()
        programs = cls.root / "programs"
        programs.mkdir()
        (programs / "python3").symlink_to(sys.executable)
        cls.engine = link_engine_parts(cls.root / "engine", (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, TEMPLATES_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, ENTRY_SCRIPT_FILE_NAME))
        stock = write_stock_profile(cls.engine)
        cls.fixtures = cls.root / "fixtures"
        shutil.copytree(FIXTURES, cls.fixtures)
        cls.profile = cls.root / "profiles" / PROFILE_NAME
        write_json(cls.profile / PROFILE_FILE_NAME, {"name": PROFILE_NAME, "brands": [BRAND]})
        modules = [{"path": str(folder)} for folder in (*HANDLER_FOLDERS, MODULE_FOLDER, AGENT_MODULE_FOLDER)]
        write_json(cls.profile / LOCAL_FOLDER_NAME / LOAD_ORDER_FILE_NAME, {"modules": modules})
        cls.result = wire_profile(str(cls.profile), BRAND, engine_root=str(cls.engine), stock_profile_folder=str(stock), home_folder=str(cls.home), platform=PLATFORM, environ={})
        cls.environ = {
            "HOME": str(cls.home),
            "PATH": os.pathsep.join([str(programs), "/usr/bin", "/bin"]),
            "PYTHONDONTWRITEBYTECODE": "1",
            WIRED_FOLDER_VARIABLE: str(cls.result.wired_folder),
        }

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    def run_script(self, script: str, *arguments: str) -> subprocess.CompletedProcess:
        """Run one of this module's scripts through the entry script of the temporary engine, as the agent runs it in a session of the wired folder."""
        command = run_line(str(self.engine), str(self.result.wired_folder), MODULE_FOLDER, script, arguments)
        return subprocess.run(["bash", "-c", command], capture_output=True, text=True, env=self.environ, cwd=str(self.root), timeout=TIMEOUT_SECONDS)

    # The Wiring //

    def test_the_wiring_has_no_issues_and_writes_the_procedure(self) -> None:
        self.assertEqual(self.result.issues.as_dicts(), [])
        written = [path for path in self.result.wired_folder.rglob("*.md") if "audit-module" in path.as_posix()]
        self.assertTrue(written)

    # The Audits //

    def test_the_audits_find_the_marker_of_one_module_and_nothing_in_the_clean_one(self) -> None:
        untidy = self.run_script("audits", str(self.fixtures / "untidy-module"))
        self.assertEqual(untidy.returncode, 0, untidy.stderr)
        [finding] = untidy.stdout.splitlines()
        self.assertTrue(finding.startswith("work_markers: README.md:3: the marker "), finding)
        tidy = self.run_script("audits", str(self.fixtures / "tidy-module"))
        self.assertEqual((tidy.returncode, tidy.stdout, tidy.stderr), (0, "", ""))

    # The Runner //

    def test_the_settings_print_each_tier_with_its_source(self) -> None:
        done = self.run_script("settings")
        self.assertEqual(done.returncode, 0, done.stderr)
        tiers = [line for line in done.stdout.splitlines() if line.startswith("tiers.")]
        self.assertEqual([line.split(" = ")[0] for line in tiers], ["tiers.reader", "tiers.verifier"])

    def test_an_inventory_of_a_new_run_folder_passes_the_gate_only_once_every_area_is_read(self) -> None:
        made = self.run_script("run-folder")
        self.assertEqual(made.returncode, 0, made.stderr)
        run_folder = Path(made.stdout.strip())
        self.assertEqual(run_folder.parent, self.profile / LOCAL_FOLDER_NAME / MODULE_DATA_FOLDER_NAME / MODULE_NAME)
        inventory_file = run_folder / "inventory.json"
        listed = self.run_script("inventory", str(self.fixtures / "tidy-module"), "--out", str(inventory_file))
        self.assertEqual(listed.returncode, 0, listed.stderr)
        inventory = json.loads(inventory_file.read_text(encoding="utf-8"))
        sources = {item["source"] for area in inventory["areas"] for item in area["items"]}
        self.assertEqual(sources, {MODULE_NAME, path_key(self.fixtures / "tidy-module"), *(path_key(folder) for folder in HANDLER_FOLDERS)})
        refused = self.run_script("gate", str(inventory_file), str(run_folder))
        self.assertEqual(refused.returncode, 1)
        self.assertIn("no ledger", refused.stdout)
        for area in inventory["areas"]:
            ledger = {
                "files_read": [{"path": entry["path"], "first_line": 1, "last_line": max(entry["last_line"], 1)} for entry in area["files"]],
                "answers": [{"item": item["id"], "status": "not-in-area", "reason": "a reason"} for item in area["items"]],
                "findings": [],
            }
            write_json(run_folder / f"{area['id']}.json", ledger)
        passed = self.run_script("gate", str(inventory_file), str(run_folder))
        self.assertEqual(passed.returncode, 0, passed.stdout)
        self.assertTrue(passed.stdout.startswith("passed:"))


class RunnerPartsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def test_a_module_with_no_items_and_no_content_type_folder_gets_the_items_of_this_module(self) -> None:
        bare = self.root / "bare"
        bare.mkdir()
        items = audit_runner.module_items(None, audit_runner.AuditTarget(bare, path_key(bare)))
        self.assertTrue(items)
        self.assertEqual({item["source"] for item in items}, {MODULE_NAME})

    def test_the_target_of_this_module_gets_its_items_once(self) -> None:
        items = audit_runner.module_items(None, audit_runner.AuditTarget(MODULE_FOLDER, MODULE_NAME))
        ids = [item["id"] for item in items]
        self.assertTrue(ids)
        self.assertEqual(len(ids), len(set(ids)))

    def test_an_items_file_names_its_source_by_the_module_key_of_the_module_beside_its_folder_and_leaves_out_a_bad_item(self) -> None:
        items_file = self.root / "pantry" / "audit" / "items.json"
        key = path_key(self.root / "pantry")
        write_json(items_file, [{"name": "jars", "question": "Are the jars labelled?", "evidence": "Each label"}, {"name": "lids"}])
        items, problem = audit_runner.file_items(items_file)
        self.assertEqual((problem, [(item["id"], item["source"]) for item in items]), ("", [(f"{key}:jars", key)]))
        write_json(items_file, {"jars": []})
        self.assertIsNone(audit_runner.file_items(items_file)[0])


if __name__ == "__main__":
    unittest.main()
