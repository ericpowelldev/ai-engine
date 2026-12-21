"""Tests of loading the wiring of each module for a brand: the shared and brand files, the phases, the pairs, the namespaces, and the issues."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
import tempfile
import textwrap
import unittest
from collections import namedtuple
from pathlib import Path

from baseline.connectors.wiring_load import (
    AMENDMENTS_LIST_NAME,
    PHASES,
    SHARED_FOLDER_NAME,
    connectors_file_of,
    load_wiring,
    phase_list_name,
    stated_amendments,
    stated_content_steps,
)
from baseline.issues.issues import Issues
from lib.names.names import path_key

# TYPES ---------------------------------------------------------------- #

Module = namedtuple("Module", ["key", "folder"])

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"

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
        + "\nAMENDMENTS = [('a-part', amend_part)]\nCONTENT_STEPS = [('fill', fill_step)]\n"
    )


# CORE - WIRING LOAD TESTS ---------------------------------------------------------------- #


class LoadWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = os.path.abspath(self._temp.name)
        self.issues = Issues()

    def module(self, relative: str) -> Module:
        """Make an empty module folder and give it as a loaded module, named by its module key."""
        folder = os.path.join(self.root, "modules", relative)
        os.makedirs(folder, exist_ok=True)
        return Module(path_key(folder), folder)

    def wiring_file(self, module: Module, folder: str, name: str, text: str) -> None:
        """Write a file of a module's wiring folder."""
        write_text(os.path.join(module.folder, "wiring", folder, name), text)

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
            self.assertEqual([connectors_file_of(wiring.folder, SHARED_FOLDER_NAME), connectors_file_of(wiring.folder, BRAND)], wiring.files)
            for phase in PHASES:
                connectors = wiring.connectors[phase]
                self.assertEqual([SHARED_FOLDER_NAME, BRAND], [connector.folder for connector in connectors])
                self.assertEqual([phase, phase], [connector.name for connector in connectors])
                results = [connector.function(None) for connector in connectors]
                self.assertEqual([(SHARED_FOLDER_NAME, f"{value}-{SHARED_FOLDER_NAME}"), (BRAND, f"{value}-{BRAND}")], results)
            self.assertEqual(["a-part", "a-part"], [part for part, _function in wiring.amendments])
            self.assertEqual(["fill", "fill"], [stage for stage, _function in wiring.content_steps])

    def test_a_brand_file_imports_the_shared_folder_of_its_own_module(self) -> None:
        module = self.module("first")
        self.wiring_file(module, SHARED_FOLDER_NAME, "common.py", "VALUE = 'common'\n")
        self.wiring_file(module, BRAND, "connectors.py", "from ..shared import common\n\ndef hand(context):\n    return common.VALUE\n\nHAND = [hand]\n")
        wirings = load_wiring([module], BRAND, self.issues)
        self.assertEqual([], self.issues.as_dicts())
        self.assertEqual("common", wirings[0].connectors["hand"][0].function(None))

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
        self.assertIn(connectors_file_of(broken.folder, SHARED_FOLDER_NAME), list(self.issues)[0].source)
        self.assertEqual([connectors_file_of(broken.folder, SHARED_FOLDER_NAME)], wirings[0].failed_files)
        self.assertEqual(["hand"], [connector.name for connector in wirings[0].connectors["hand"]])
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
        self.assertEqual(["hand"], [connector.name for connector in wirings[0].connectors["hand"]])
        self.assertEqual([], wirings[0].connectors["read"])
        self.assertEqual(["a-part"], [part for part, _function in wirings[0].amendments])
        self.assertEqual([], wirings[0].content_steps)
        self.assertEqual(5, len(self.issues))
        self.assertTrue(any(AMENDMENTS_LIST_NAME in issue.message for issue in self.issues))

    def test_two_modules_whose_folders_share_a_final_name_wire_apart_with_their_own_code(self) -> None:
        first = self.full_module("one/till", "one")
        second = self.full_module("two/till", "two")
        wirings = load_wiring([first, second], BRAND, self.issues)
        self.assertEqual([], self.issues.as_dicts())
        self.assertNotEqual(first.key, second.key)
        values = [wiring.connectors["write"][1].function(None)[1] for wiring in wirings]
        self.assertEqual([f"one-{BRAND}", f"two-{BRAND}"], values)

    def test_stated_pairs_carry_the_module_key_in_load_order(self) -> None:
        first = self.full_module("first", "one")
        second = self.full_module("second", "two")
        wirings = load_wiring([first, second], BRAND, self.issues)
        self.assertEqual([first.key, first.key, second.key, second.key], [module for _part, _function, module in stated_amendments(wirings)])
        steps = stated_content_steps(wirings)
        self.assertEqual([(first.key, "fill"), (first.key, "fill"), (second.key, "fill"), (second.key, "fill")], [(module, stage) for module, stage, _function in steps])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
