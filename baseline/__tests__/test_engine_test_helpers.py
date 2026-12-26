"""Tests of the wiring helpers shared by the engine's tests: the clock that a test moves, the agent module's folder of a brand, the files of a temporary profile, and a wiring run of a temporary profile on a temporary engine root and home."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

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
    FakeClock,
    LoadedModule,
    agent_module_folder,
    amendment_added_text,
    check_machine_is_unnoted,
    files_under,
    link_engine_parts,
    module_source,
    stock_brand,
    stock_limits,
    wire_temporary_profile,
    wired_skill_text,
    wiring_file,
    write_json,
    write_skill_module,
    write_stock_profile,
    write_temporary_profile,
    write_text,
)
from baseline.features.launching.launchers import write_record
from baseline.features.launching.machine_changes import MACHINE_KEY
from baseline.features.wiring.wire_profile import wire_profile
from baseline.features.issues.issues import module_text
from baseline.file_names import (
    LOCAL_FOLDER_NAME,
    MODULE_FILE_NAME,
    MODULES_FOLDER_NAME,
    PROFILE_FILE_NAME,
    PROFILES_FOLDER_NAME,
    STOCK_PROFILE_FOLDER_NAME,
)
from lib.documents.markers import amendable_parts
from lib.forms.skill import skill_problem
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

    def test_the_stock_brand_is_the_one_an_agent_module_of_the_engine_is_named_for(self) -> None:
        self.assertTrue((agent_module_folder(stock_brand()) / MODULE_FILE_NAME).is_file())

    # Wiring File //

    def write_wiring_module(self) -> Path:
        """Write a module whose wiring has a connectors file and a file that imports its sibling by a relative import, in the brand folder and in the shared folder."""
        module = self.root / "modules" / "pantry"
        write_json(module / MODULE_FILE_NAME, {"features": {"shelf": True}})
        for folder in (BRAND, "shared"):
            write_text(module / "features" / "shelf" / "wiring" / folder / "connectors.py", "def hand(context):\n    pass\n\nHAND = [hand]\n")
            write_text(module / "features" / "shelf" / "wiring" / folder / "sibling.py", f"VALUE = {folder!r}\n")
            write_text(module / "features" / "shelf" / "wiring" / folder / "user.py", "from . import sibling\n\nSEEN = sibling.VALUE\n")
        return module

    def test_a_wiring_file_imports_its_relative_siblings_from_the_brand_folder_and_the_shared_folder(self) -> None:
        module = self.write_wiring_module()
        self.assertEqual(wiring_file(module, "shelf", BRAND, "user").SEEN, BRAND)
        self.assertEqual(wiring_file(module, "shelf", "shared", "user").SEEN, "shared")

    def test_a_wiring_file_that_does_not_exist_fails_to_import(self) -> None:
        module = self.write_wiring_module()
        with self.assertRaises(ImportError):
            wiring_file(module, "shelf", BRAND, "absent")

    # Amended Skill Helpers //

    def test_the_added_text_of_an_amendment_is_the_text_under_its_first_heading(self) -> None:
        amendment = self.root / "amendment.md"
        write_text(amendment, "# Title\n\n## Records\n\nAdded text.\n\n## Other\n\nNot this.\n")
        self.assertEqual(amendment_added_text(amendment), "Added text.")
        write_text(amendment, "## Records\n\n")
        with self.assertRaises(AssertionError):
            amendment_added_text(amendment)

    def test_the_wired_text_of_a_skill_needs_exactly_one_wired_file_of_it(self) -> None:
        wired = self.root / "wired"
        write_text(wired / "skills" / "wrap.md", "Wrapped.")
        result = SimpleNamespace(wired_folder=wired)
        self.assertEqual(wired_skill_text(result, "wrap"), "Wrapped.")
        with self.assertRaises(AssertionError):
            wired_skill_text(result, "open")

    def test_a_skill_module_hands_its_skill_with_the_amendable_part(self) -> None:
        module = write_skill_module(self.root / "bakery-day", "wrap", "Records")
        handed = []
        wiring_file(module, "skill", "shared", "connectors").HAND[0](SimpleNamespace(handoffs=SimpleNamespace(hand=lambda name, value: handed.append(value))))
        self.assertIsNone(skill_problem(handed[0]))
        self.assertEqual((handed[0]["name"], [part.name for part in amendable_parts(handed[0]["body"])[0]]), ("wrap", ["Records"]))

    # Temporary Profile //

    def written_parts(self, *modules: LoadedModule) -> dict:
        """Write a temporary profile that loads the modules and read its file."""
        profile = self.root / "pantry"
        write_temporary_profile(profile, BRAND, modules)
        return read_json(profile / PROFILE_FILE_NAME)

    def test_the_profile_names_and_lists_each_module_and_configures_only_what_is_given(self) -> None:
        first, second, third = self.root / "first", self.root / "second", self.root / "other" / "first"
        stated = LoadedModule(first, options={"a": 1, "features": {"b": True}})
        parts = self.written_parts(stated, LoadedModule(second, enabled=False), LoadedModule(third))
        names = list(parts["modules"])
        self.assertEqual((parts["name"], list(parts["modules"].values())), ("pantry", [str(first), str(second), str(third)]))
        self.assertEqual(parts["load_order"], ["...", *names])
        self.assertEqual(parts["configuration"], {names[0]: {"options": {"a": 1}, "features": {"b": True}}, names[1]: {"enabled": False}})

    def test_the_agent_module_gets_the_addons_off_unless_its_options_state_the_feature(self) -> None:
        agent = agent_module_folder(BRAND)
        for options, on in ((None, False), ({"x": 1}, False), ({"features": {"addons": True}}, True)):
            with self.subTest(options=options):
                (stated,) = self.written_parts(LoadedModule(agent, options=options))["configuration"].values()
                self.assertEqual(stated["features"], {"addons": on})

    def test_the_key_of_a_loaded_module_is_made_from_its_folder_path(self) -> None:
        self.assertEqual(LoadedModule(self.root / "first").key, path_key(self.root / "first"))
        self.assertEqual(module_source(self.root / "first"), f"module {os.path.abspath(self.root / 'first')}")

    # Limits //

    def test_a_temporary_engine_states_the_limits_of_the_real_one_with_a_tests_changes_over_them(self) -> None:
        own = read_json(ENGINE_SOURCE_ROOT / PROFILES_FOLDER_NAME / STOCK_PROFILE_FOLDER_NAME / PROFILE_FILE_NAME)["limits"]
        body = own["general"]["body"] + 1
        for changes, general in ((None, own["general"]), ({"general": {"body": body}}, {**own["general"], "body": body})):
            with self.subTest(changes=changes):
                stock = write_stock_profile(self.root / "engine", limits=changes)
                self.assertEqual(read_json(stock / PROFILE_FILE_NAME)["limits"], {**own, "general": general})

    def test_the_limits_of_a_wiring_run_are_stated_by_its_profile(self) -> None:
        body = stock_limits()["general"]["body"] + 1
        resolved = wire_temporary_profile(self.root, BRAND, [], limits={"general": {"body": body}}).result.resolved
        self.assertEqual((resolved.limits["general"]["body"], resolved.limit_defaults), (body, stock_limits()))

    # Wiring Run //

    def test_a_wiring_run_stays_under_the_temporary_folder_and_can_run_again_on_it(self) -> None:
        home_before = os.environ.get("HOME")
        wiring = wire_temporary_profile(self.root, BRAND, [], profile_name="pantry")
        self.assertEqual(os.environ.get("HOME"), home_before)
        self.assertEqual(wiring.wired_folder, wiring.result.wired_folder)
        self.assertEqual(wiring.profile, self.root / "profiles" / "pantry")
        for path in (wiring.wired_folder, wiring.engine, wiring.home):
            self.assertTrue(path.is_relative_to(self.root), path)
        self.assertEqual([part for part in WIRING_ENGINE_PARTS if not os.path.samefile(ENGINE_SOURCE_ROOT / part, wiring.engine / part) and (ENGINE_SOURCE_ROOT / part).is_dir()], [])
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
            result = wire_profile(str(stock), BRAND, engine_root=str(engine), stock_profile_folder=str(stock), home_folder=str(home), platform="linux", environ=dict(os.environ))
        self.assertTrue(result.wired_folder.is_relative_to(self.root))
        self.assertTrue((stock / LOCAL_FOLDER_NAME).is_dir())
        self.assertFalse((real_profile / LOCAL_FOLDER_NAME).exists())
        self.assertEqual(files_under(real_profile.parent), before)

    def test_an_engine_whose_record_notes_a_change_to_the_machine_stops_the_test(self) -> None:
        check_machine_is_unnoted(self.root)
        write_record(self.root, {MACHINE_KEY: {"path_entry": "bin"}})
        with self.assertRaises(AssertionError):
            check_machine_is_unnoted(self.root)

    def test_the_module_source_names_the_folder_and_the_label(self) -> None:
        folder = self.root / "bakery"
        write_json(folder / MODULE_FILE_NAME, {"name": "Bakery"})
        self.assertEqual(module_source(folder), f"module {module_text(os.path.abspath(folder), 'Bakery')}")

    def test_a_wiring_run_finds_no_program_of_the_machine_on_its_path(self) -> None:
        module = self.root / "probe"
        write_json(module / MODULE_FILE_NAME, {"name": "probe", "features": {"shelf": True}})
        write_text(module / "features" / "shelf" / "wiring" / "shared" / "connectors.py", PROBE_CONNECTORS)
        path_before = os.environ.get("PATH")
        wiring = wire_temporary_profile(self.root, BRAND, [LoadedModule(module)])
        self.assertEqual(os.environ.get("PATH"), path_before)
        self.assertEqual(wiring.result.issues.as_dicts(), [])
        seen = read_json(wiring.home / PROBE_FILE_NAME)
        self.assertEqual(seen, {"path": str(self.root / "programs"), "programs": []})
        self.assertEqual(os.listdir(self.root / "programs"), [])

    def test_a_fake_clock_moves_only_on_a_sleep_and_runs_the_hook_of_each_sleep(self) -> None:
        sleeps = []
        fake = FakeClock(100.0, on_sleep=lambda: sleeps.append(fake.now()))
        clock = fake.clock()
        self.assertEqual(clock.now(), 100.0)
        clock.sleep(5)
        clock.sleep(2.5)
        self.assertEqual(clock.now(), 107.5)
        self.assertEqual(sleeps, [105.0, 107.5])

    def test_a_fake_clock_with_no_hook_sleeps_without_one(self) -> None:
        fake = FakeClock(0.0)
        fake.sleep(3)
        self.assertEqual(fake.now(), 3.0)


if __name__ == "__main__":
    unittest.main()
