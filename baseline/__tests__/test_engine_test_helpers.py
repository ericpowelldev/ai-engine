"""Tests of the wiring helpers shared by the engine's tests: the agent module's folder of a brand, the files of a temporary profile, and a wiring run of a temporary profile on a temporary engine root and home."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from baseline.__tests__.engine_test_helpers import (
    ENGINE_SOURCE_ROOT,
    WIRING_ENGINE_PARTS,
    LoadedModule,
    agent_module_folder,
    amendment_added_text,
    files_under,
    link_engine_parts,
    module_source,
    wire_temporary_profile,
    wired_procedure_text,
    write_json,
    write_temporary_profile,
    write_text,
)
from baseline.connectors.wire_profile import wire_profile
from baseline.file_names import (
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    MODULE_CONFIG_FILE_NAME,
    MODULE_FILE_NAME,
    MODULES_FOLDER_NAME,
    PROFILE_FILE_NAME,
    PROFILES_FOLDER_NAME,
    STOCK_PROFILE_FOLDER_NAME,
)
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
PROBE_FILE_NAME = "probe.json"

# The connectors file of a module that records, in the home, the path that the wiring runs with and each shell program that a search of that path finds.
PROBE_CONNECTORS = f"""import json
import os
import shutil
from pathlib import Path


def hand_probe(context):
    found = [shutil.which(name) for name in ("sh", "bash", "python3", "git")]
    record = {{"path": os.environ["PATH"], "programs": [program for program in found if program]}}
    (Path(os.environ["HOME"]) / "{PROBE_FILE_NAME}").write_text(json.dumps(record), encoding="utf-8")


HAND = [hand_probe]
"""

# HELPERS ---------------------------------------------------------------- #


def read_json(path: Path) -> dict:
    """Read a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


# CORE - TESTS ---------------------------------------------------------------- #


class EngineTestHelpersTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    # Agent Module Folder //

    def test_the_agent_module_folder_of_a_brand_sits_in_the_real_engine_and_names_the_brand(self) -> None:
        folder = agent_module_folder(BRAND)
        self.assertEqual(folder.parent, ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME)
        self.assertTrue(folder.name.endswith(BRAND))
        self.assertNotEqual(agent_module_folder("brandy"), folder)

    # Wrap Procedure Helpers //

    def test_the_added_text_of_an_amendment_is_the_text_under_its_first_heading(self) -> None:
        amendment = self.root / "amendment.md"
        write_text(amendment, "# Title\n\n## Records\n\nAdded text.\n\n## Other\n\nNot this.\n")
        self.assertEqual(amendment_added_text(amendment), "Added text.")
        write_text(amendment, "## Records\n\n")
        with self.assertRaises(AssertionError):
            amendment_added_text(amendment)

    def test_the_wired_text_of_a_procedure_needs_exactly_one_wired_file_of_it(self) -> None:
        wired = self.root / "wired"
        write_text(wired / "procedures" / "wrap.md", "Wrapped.")
        result = SimpleNamespace(wired_folder=wired)
        self.assertEqual(wired_procedure_text(result, "wrap"), "Wrapped.")
        with self.assertRaises(AssertionError):
            wired_procedure_text(result, "open")

    # Temporary Profile //

    def test_the_profile_lists_each_module_by_its_path_with_options_and_enabled_only_where_given(self) -> None:
        profile = self.root / "pantry"
        first, second = self.root / "first", self.root / "second"
        write_temporary_profile(profile, BRAND, [LoadedModule(first, settings={"a": 1}), LoadedModule(second, enabled=False)])
        self.assertEqual(read_json(profile / PROFILE_FILE_NAME), {"name": "pantry", "brands": [BRAND]})
        entries = read_json(profile / LOCAL_FOLDER_NAME / LOAD_ORDER_FILE_NAME)["modules"]
        self.assertEqual(entries, [{"path": str(first), "options": {"a": 1}}, {"path": str(second), "enabled": False}])
        self.assertFalse((profile / MODULE_CONFIG_FILE_NAME).exists())

    def test_a_profile_never_has_a_module_config(self) -> None:
        profile = self.root / "pantry"
        write_json(profile / MODULE_CONFIG_FILE_NAME, {"envs": {}})
        write_temporary_profile(profile, BRAND, [LoadedModule(self.root / "first", settings={})])
        self.assertFalse((profile / MODULE_CONFIG_FILE_NAME).exists())
        entries = read_json(profile / LOCAL_FOLDER_NAME / LOAD_ORDER_FILE_NAME)["modules"]
        self.assertEqual(entries[0]["options"], {})

    def test_the_key_of_a_loaded_module_is_made_from_its_folder_path(self) -> None:
        self.assertEqual(LoadedModule(self.root / "first").key, path_key(self.root / "first"))
        self.assertEqual(module_source(self.root / "first"), f"module {path_key(self.root / 'first')}")

    # Wiring Run //

    def test_a_wiring_run_stays_under_the_temporary_folder_and_can_run_again_on_it(self) -> None:
        home_before = os.environ.get("HOME")
        wiring = wire_temporary_profile(self.root, BRAND, [], profile_name="pantry")
        self.assertEqual(os.environ.get("HOME"), home_before)
        self.assertEqual(wiring.wired_folder, wiring.result.wired_folder)
        self.assertEqual(wiring.profile, self.root / "profiles" / "pantry")
        for path in (wiring.wired_folder, wiring.engine, wiring.home):
            self.assertTrue(path.is_relative_to(self.root), path)
        self.assertEqual(sorted(part.name for part in wiring.engine.iterdir() if part.is_symlink()), sorted(WIRING_ENGINE_PARTS))
        again = wire_temporary_profile(self.root, BRAND, [], profile_name="pantry")
        self.assertEqual(again.wired_folder, wiring.wired_folder)

    def test_wiring_the_engines_own_profile_on_a_temporary_engine_leaves_the_real_engine_untouched(self) -> None:
        real_profile = ENGINE_SOURCE_ROOT / PROFILES_FOLDER_NAME / STOCK_PROFILE_FOLDER_NAME
        before = files_under(real_profile.parent)
        engine = link_engine_parts(self.root / "engine", (*WIRING_ENGINE_PARTS, PROFILES_FOLDER_NAME))
        home = self.root / "home"
        programs = self.root / "programs"
        for folder in (home, programs):
            folder.mkdir()
        stock = engine / PROFILES_FOLDER_NAME / STOCK_PROFILE_FOLDER_NAME
        with mock.patch.dict(os.environ, {"HOME": str(home), "USERPROFILE": str(home), "PATH": str(programs)}):
            result = wire_profile(str(stock), BRAND, engine_root=str(engine), stock_profile_folder=str(stock), home_folder=str(home), platform="linux")
        self.assertTrue(result.wired_folder.is_relative_to(self.root))
        self.assertTrue((stock / LOCAL_FOLDER_NAME).is_dir())
        self.assertFalse((real_profile / LOCAL_FOLDER_NAME).exists())
        self.assertEqual(files_under(real_profile.parent), before)

    def test_a_wiring_run_finds_no_program_of_the_machine_on_its_path(self) -> None:
        module = self.root / "probe"
        write_json(module / MODULE_FILE_NAME, {"name": "probe", "engine_version": "1.0.0", "options": {}, "content_types": [], "scripts": {}})
        write_text(module / "wiring" / "shared" / "connectors.py", PROBE_CONNECTORS)
        path_before = os.environ.get("PATH")
        wiring = wire_temporary_profile(self.root, BRAND, [LoadedModule(module)])
        self.assertEqual(os.environ.get("PATH"), path_before)
        self.assertEqual(wiring.result.issues.as_dicts(), [])
        seen = read_json(wiring.home / PROBE_FILE_NAME)
        self.assertEqual(seen, {"path": str(self.root / "programs"), "programs": []})
        self.assertEqual(os.listdir(self.root / "programs"), [])


if __name__ == "__main__":
    unittest.main()
