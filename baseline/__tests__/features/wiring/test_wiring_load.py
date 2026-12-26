"""Tests of loading the wiring of each module for a brand: the shared and brand files, the phases, the pairs, the namespaces, and the issues."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import sys
import tempfile
import textwrap
import unittest
from collections import namedtuple
from pathlib import Path
from typing import Dict, Optional

from baseline.features.content.steps import STAGE_AMEND, STAGE_FILL
from baseline.features.wiring.wiring_load import (
    AMENDMENTS_LIST_NAME,
    PHASES,
    SHARED_FOLDER_NAME,
    connectors_file_of,
    load_wiring,
    phase_list_name,
    stated_amendments,
    stated_content_steps,
    wiring_brands,
)
from baseline.features.issues.issues import Issues
from baseline.features.modules.module_code import import_module_file
from baseline.file_names import ENGINE_ROOT
from lib.__tests__.links import make_link
from lib.names.names import path_key

# TYPES ---------------------------------------------------------------- #

Module = namedtuple("Module", ["key", "folder", "features"])

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"

# The feature that holds the wiring of a module of these tests, unless a test names another.
FEATURE = "till"

# HELPERS ---------------------------------------------------------------- #


def write_text(path: str, text: str) -> None:
    """Write a dedented text, creating the folders above it."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(textwrap.dedent(text), encoding="utf-8")


def full_connectors_file(label: str) -> str:
    """Give a connectors file with one connector per phase, an amendment, and a content step, each returning the label of its file and its sibling's value."""
    phase_lists = "\n".join(f"{phase_list_name(phase)} = [{phase}]" for phase in PHASES)
    phase_functions = "\n".join(f"def {phase}(context):\n    return ({label!r}, sibling.VALUE)\n" for phase in PHASES)
    return (
        "from . import sibling\n\n"
        + phase_functions
        + "\ndef amend_part(value):\n    return value\n\n"
        + "def fill_step(text, facts, issues):\n    return text\n\n"
        + phase_lists
        + "\nAMENDMENTS = [('a-part', amend_part)]\nCONTENT_STEPS = [fill_step]\n"
    )


# CORE - WIRING LOAD TESTS ---------------------------------------------------------------- #


class LoadWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = os.path.abspath(self._temp.name)
        self.issues = Issues()

    def module(self, relative: str, features: Optional[Dict[str, bool]] = None) -> Module:
        """Make a module folder with only a module.json and give it as a loaded module, named by its module key, with the features given or the one feature on."""
        folder = os.path.join(self.root, "modules", relative)
        write_text(os.path.join(folder, "module.json"), "{}")
        return Module(path_key(folder), folder, {FEATURE: True} if features is None else features)

    def wiring_file(self, module: Module, folder: str, name: str, text: str, feature: str = FEATURE) -> None:
        """Write a file of a feature's wiring folder."""
        write_text(os.path.join(module.folder, "features", feature, "wiring", folder, name), text)

    def full_module(self, relative: str, value: str) -> Module:
        """Make a module whose shared and brand files each state every list, with a sibling file of the same name in each folder."""
        module = self.module(relative)
        for folder in (SHARED_FOLDER_NAME, BRAND):
            self.wiring_file(module, folder, "sibling.py", f"VALUE = {value + '-' + folder!r}\n")
            self.wiring_file(module, folder, "connectors.py", full_connectors_file(folder))
        return module

    def test_each_module_loads_its_shared_then_its_brand_file_with_its_own_siblings(self) -> None:
        first = self.full_module("first", "one")
        second = self.full_module("second", "two")
        wirings = load_wiring([first, second], BRAND, self.issues)
        self.assertEqual([], self.issues.as_dicts())
        self.assertEqual([first.key, second.key], [wiring.key for wiring in wirings])
        for wiring, value in zip(wirings, ("one", "two")):
            self.assertEqual([connectors_file_of(wiring.folder, FEATURE, SHARED_FOLDER_NAME), connectors_file_of(wiring.folder, FEATURE, BRAND)], wiring.files)
            for phase in PHASES:
                connectors = wiring.connectors[phase]
                self.assertEqual([f"{FEATURE}.{phase}"] * 2, [connector.name for connector in connectors])
                results = [connector.function(None) for connector in connectors]
                self.assertEqual([(SHARED_FOLDER_NAME, f"{value}-{SHARED_FOLDER_NAME}"), (BRAND, f"{value}-{BRAND}")], results)
            self.assertEqual(["a-part", "a-part"], [part for part, _function in wiring.amendments])
            self.assertEqual([f"{FEATURE}.fill_step"] * 2, [step.name for step in wiring.content_steps])

    def test_a_wiring_file_imports_the_shared_wiring_its_feature_and_another_feature_of_its_own_module(self) -> None:
        wired = []
        for name in ("one", "two"):
            module = self.module(name)
            write_text(os.path.join(module.folder, "features", FEATURE, "ledger.py"), f"VALUE = 'ledger of {name}'\n")
            write_text(os.path.join(module.folder, "features", "drawer", "coins.py"), f"from ..{FEATURE}.ledger import VALUE as LEDGER\n\nVALUE = 'coins with ' + LEDGER\n")
            self.wiring_file(module, SHARED_FOLDER_NAME, "common.py", "VALUE = 'common'\n")
            self.wiring_file(module, BRAND, "connectors.py", "from ..shared import common\nfrom ...ledger import VALUE\nfrom ....drawer import coins\n\ndef hand(context):\n    return common.VALUE, VALUE, coins.VALUE\n\nHAND = [hand]\n")
            wired.append(module)
        wirings = load_wiring(wired, BRAND, self.issues)
        self.assertEqual([], self.issues.as_dicts())
        seen = [wiring.connectors["hand"][0].function(None) for wiring in wirings]
        self.assertEqual([("common", f"ledger of {name}", f"coins with ledger of {name}") for name in ("one", "two")], seen)

    def test_the_features_that_are_on_load_in_the_order_the_module_lists_them_shared_before_brand_in_each(self) -> None:
        module = self.module("many", {"second": True, "off": False, "first": True})
        for feature in ("first", "off", "second"):
            for folder in (BRAND, SHARED_FOLDER_NAME):
                self.wiring_file(module, folder, "connectors.py", f"def hand_{folder}(context):\n    pass\n\nHAND = [hand_{folder}]\n", feature)
        wiring = load_wiring([module], BRAND, self.issues)[0]
        self.assertEqual(["second.hand_shared", f"second.hand_{BRAND}", "first.hand_shared", f"first.hand_{BRAND}"], [connector.name for connector in wiring.connectors["hand"]])
        self.assertEqual([BRAND], wiring_brands(module.folder, module.features))

    def test_a_second_load_reads_a_changed_file_again(self) -> None:
        module = self.module("first")
        for value in ("old", "newer"):
            self.wiring_file(module, BRAND, "connectors.py", f"def hand(context):\n    return {value!r}\n\nHAND = [hand]\n")
            self.assertEqual(value, load_wiring([module], BRAND, self.issues)[0].connectors["hand"][0].function(None))

    def test_a_module_first_loaded_through_a_link_loads_more_of_its_code_after_the_link_is_gone(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            module, link = Path(temporary, "bakery"), Path(temporary, "link")
            for name in ("oven", "tray"):
                file = module / "features" / name / f"{name}.py"
                file.parent.mkdir(parents=True)
                file.write_text(f"NAME = {name!r}\n", encoding="utf-8")
            (module / "module.json").write_text("{}", encoding="utf-8")
            make_link(module, link)
            self.assertEqual(import_module_file(link / "features" / "oven" / "oven.py").NAME, "oven")
            link.unlink()
            self.assertEqual(import_module_file(module / "features" / "tray" / "tray.py").NAME, "tray")

    def test_the_code_of_the_baseline_is_the_one_imported_everywhere(self) -> None:
        self.assertIs(sys.modules["baseline.file_names"], import_module_file(Path(ENGINE_ROOT) / "baseline" / "file_names.py"))

    def test_another_brand_folder_does_not_load(self) -> None:
        module = self.module("first")
        self.wiring_file(module, "brandy", "connectors.py", "def hand(context):\n    pass\n\nHAND = [hand]\n")
        wirings = load_wiring([module], BRAND, self.issues)
        self.assertEqual([], wirings[0].files)
        self.assertTrue(all(not connectors for connectors in wirings[0].connectors.values()))

    def test_a_module_without_wiring_has_empty_lists_and_no_issue(self) -> None:
        wirings = load_wiring([self.module("plain")], BRAND, self.issues)
        self.assertEqual(1, len(wirings))
        self.assertEqual(set(PHASES), set(wirings[0].connectors))
        self.assertEqual(([], [], []), (wirings[0].amendments, wirings[0].content_steps, wirings[0].files))
        self.assertEqual(0, len(self.issues))

    def test_shared_is_never_a_brand(self) -> None:
        module = self.full_module("first", "one")
        self.assertEqual([], load_wiring([module], SHARED_FOLDER_NAME, self.issues))
        self.assertEqual(1, len(self.issues))

    def test_a_file_that_fails_to_load_is_an_issue_and_the_other_files_still_load(self) -> None:
        broken = self.module("broken")
        self.wiring_file(broken, SHARED_FOLDER_NAME, "connectors.py", "import a_module_that_is_nowhere\n")
        self.wiring_file(broken, BRAND, "connectors.py", "def hand(context):\n    pass\n\nHAND = [hand]\n")
        healthy = self.full_module("healthy", "two")
        wirings = load_wiring([broken, healthy], BRAND, self.issues)
        self.assertEqual(1, len(self.issues))
        self.assertIn(connectors_file_of(broken.folder, FEATURE, SHARED_FOLDER_NAME), list(self.issues)[0].source)
        self.assertEqual([connectors_file_of(broken.folder, FEATURE, SHARED_FOLDER_NAME)], wirings[0].failed_files)
        self.assertEqual([f"{FEATURE}.hand"], [connector.name for connector in wirings[0].connectors["hand"]])
        self.assertEqual(2, len(wirings[1].connectors["last"]))

    def test_wrong_shaped_lists_and_items_are_issues_and_the_rest_is_kept(self) -> None:
        module = self.module("odd")
        self.wiring_file(
            module,
            BRAND,
            "connectors.py",
            """
            def hand(context):
                pass

            def amend_part(value):
                return value

            HAND = [hand, "not a function"]
            READ = hand
            AMENDMENTS = [("a-part", amend_part), ("no function",), (3, amend_part)]
            CONTENT_STEPS = "fill"
            """,
        )
        wirings = load_wiring([module], BRAND, self.issues)
        self.assertEqual([f"{FEATURE}.hand"], [connector.name for connector in wirings[0].connectors["hand"]])
        self.assertEqual([], wirings[0].connectors["read"])
        self.assertEqual(["a-part"], [part for part, _function in wirings[0].amendments])
        self.assertEqual([], wirings[0].content_steps)
        # The two wrong amendments give the same issue, which is kept once.
        self.assertEqual(4, len(self.issues))
        self.assertTrue(any(AMENDMENTS_LIST_NAME in issue.message for issue in self.issues))

    def test_a_content_step_states_its_stage_in_a_pair_and_an_unknown_one_is_an_issue(self) -> None:
        module = self.module("staged")
        lines = "def early(text, facts, issues):\n    return text\n\ndef plain(text, facts, issues):\n    return text\n\n"
        self.wiring_file(module, BRAND, "connectors.py", lines + f"CONTENT_STEPS = [({STAGE_AMEND!r}, early), plain, ('never', plain), ({STAGE_AMEND!r}, 'early'), 3]\n")
        steps = load_wiring([module], BRAND, self.issues)[0].content_steps
        self.assertEqual([(f"{FEATURE}.early", STAGE_AMEND), (f"{FEATURE}.plain", STAGE_FILL)], [(step.name, step.stage) for step in steps])
        # The two items without a function give the same issue, which is kept once.
        self.assertEqual(2, len(self.issues))
        self.assertIn("'never'", list(self.issues)[0].message)

    def test_a_connectors_file_that_exits_is_an_issue_and_ends_nothing(self) -> None:
        module = self.module("exiting")
        write_text(connectors_file_of(module.folder, FEATURE, SHARED_FOLDER_NAME), "import sys\n\nsys.exit(0)\n")
        wirings = load_wiring([module], BRAND, self.issues)
        self.assertEqual(1, len(self.issues))
        self.assertEqual(1, len(wirings[0].failed_files))

    def test_two_modules_whose_folders_share_a_final_name_wire_apart_with_their_own_code(self) -> None:
        first = self.full_module("one/till", "one")
        second = self.full_module("two/till", "two")
        wirings = load_wiring([first, second], BRAND, self.issues)
        self.assertEqual([], self.issues.as_dicts())
        self.assertNotEqual(first.key, second.key)
        values = [wiring.connectors["write"][1].function(None)[1] for wiring in wirings]
        self.assertEqual([f"one-{BRAND}", f"two-{BRAND}"], values)

    def test_stated_amendments_and_steps_carry_the_module_key_in_load_order(self) -> None:
        first = self.full_module("first", "one")
        second = self.full_module("second", "two")
        wirings = load_wiring([first, second], BRAND, self.issues)
        self.assertEqual([first.key, first.key, second.key, second.key], [module for _part, _function, module in stated_amendments(wirings)])
        steps = stated_content_steps(wirings)
        self.assertEqual([first.key, first.key, second.key, second.key], [step.module for step in steps])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
