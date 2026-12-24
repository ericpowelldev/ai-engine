"""Tests of the machine files of a process folder."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from baseline.features.machines.machine_files import (
    PROFILES_USED_FIELD,
    MachineFile,
    machine_of_host,
    new_machine_file,
    read_machine_files,
    set_value,
    stated_value,
    take_in_values,
    write_machine_file,
)
from baseline.file_names import MACHINES_FOLDER_NAME

# CORE - FILE TESTS ---------------------------------------------------------------- #


class MachineFilesTest(unittest.TestCase):
    def setUp(self) -> None:
        """Make a process folder in a temporary place."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.process = temporary.name
        self.folder = Path(temporary.name) / MACHINES_FOLDER_NAME

    def put(self, name: str, content: object) -> None:
        """Write a file of the machines folder, text as is and anything else as JSON."""
        self.folder.mkdir(exist_ok=True)
        text = content if isinstance(content, str) else json.dumps(content)
        (self.folder / name).write_text(text, encoding="utf-8")

    def test_a_missing_folder_gives_nothing(self) -> None:
        self.assertEqual(read_machine_files(self.process), ([], []))

    def test_files_come_in_name_order_and_each_problem_is_a_line(self) -> None:
        self.put("till.json", {"host": "TILL", "envs": {"OVEN": None, "PRICE": 3}, "profiles": {"cake": "x"}, "colour": "red"})
        self.put("oven.json", {"host": 4, "envs": []})
        self.put("broken.json", "{nope")
        self.put("list.json", [])
        self.put("README.md", "about")
        files, problems = read_machine_files(self.process)
        self.assertEqual([machine.name for machine in files], ["oven", "till"])
        self.assertEqual(len(problems), 7)
        self.assertEqual((files[0].host, files[0].envs), ("", {}))
        self.assertEqual((files[1].envs, files[1].profiles), ({"PRICE": 3}, {"cake": {}}))

    def test_the_profiles_used_are_limited_only_by_a_list_of_names(self) -> None:
        self.put("oven.json", {PROFILES_USED_FIELD: ["cake", 3]})
        self.put("shelf.json", {PROFILES_USED_FIELD: "cake"})
        self.put("till.json", {})
        files, problems = read_machine_files(self.process)
        self.assertEqual([machine.profiles_used for machine in files], [["cake"], None, None])
        self.assertEqual(len(problems), 2)

    def test_a_host_matches_whatever_its_case_and_domain(self) -> None:
        files = [MachineFile("", "none", {}), MachineFile("", "till", {"host": "Till-Mac.lan"})]
        self.assertIs(machine_of_host(files, "TILL-MAC.local"), files[1])
        self.assertIsNone(machine_of_host(files, "oven"))
        self.assertIsNone(machine_of_host(files, ""))

    def test_a_new_file_needs_a_good_name_that_is_free(self) -> None:
        for name in ("Till", "till_one", "../till", ""):
            with self.subTest(name=name), self.assertRaises(ValueError):
                new_machine_file(self.process, name, "TILL")
        self.put("till.json", "{nope")
        with self.assertRaises(ValueError):
            new_machine_file(self.process, "till", "TILL")

    def test_a_write_creates_the_folder_and_happens_only_for_a_change(self) -> None:
        machine = new_machine_file(self.process, "till", "TILL")
        self.assertTrue(write_machine_file(machine))
        self.assertFalse(write_machine_file(machine))
        set_value(machine, "OVEN", "")
        self.assertTrue(write_machine_file(machine))
        self.assertEqual(read_machine_files(self.process)[0][0].envs, {"OVEN": ""})

    def test_a_write_keeps_unknown_fields_the_order_and_a_layout_that_states_the_same(self) -> None:
        self.put("till.json", '{"colour":"red","host":"TILL"}')
        machine = read_machine_files(self.process)[0][0]
        self.assertFalse(write_machine_file(machine))
        set_value(machine, "OVEN", "a")
        write_machine_file(machine)
        self.assertEqual(list(read_machine_files(self.process)[0][0].data), ["colour", "host", "envs"])


# CORE - VALUE TESTS ---------------------------------------------------------------- #


class MachineValuesTest(unittest.TestCase):
    def machine(self, **data: object) -> MachineFile:
        """Make a machine file in memory."""
        return MachineFile("", "till", dict(data))

    def test_the_nearest_profile_of_the_chain_wins_over_envs(self) -> None:
        machine = self.machine(envs={"OVEN": "all", "TRAY": ""}, profiles={"bread": {"OVEN": "bread"}, "rye": {"OVEN": "rye"}})
        self.assertEqual(stated_value(machine, ["rye", "bread"], "OVEN"), "rye")
        self.assertEqual(stated_value(machine, ["spelt", "bread"], "OVEN"), "bread")
        self.assertEqual(stated_value(machine, ["cake"], "OVEN"), "all")
        self.assertEqual(stated_value(machine, ["cake"], "TRAY"), "")
        self.assertIsNone(stated_value(machine, ["cake"], "TILL"))

    def test_a_value_for_every_profile_replaces_those_of_single_ones(self) -> None:
        machine = self.machine(profiles={"bread": {"OVEN": "a"}, "cake": {"OVEN": "b", "TRAY": "c"}})
        set_value(machine, "OVEN", "d")
        self.assertEqual((machine.envs, machine.profiles), ({"OVEN": "d"}, {"cake": {"TRAY": "c"}}))

    def test_a_value_for_one_profile_is_set_only_there(self) -> None:
        machine = self.machine(envs={"OVEN": "a"})
        set_value(machine, "OVEN", "b", "bread")
        self.assertEqual((machine.envs, machine.profiles), ({"OVEN": "a"}, {"bread": {"OVEN": "b"}}))

    def test_agreeing_values_are_taken_in_for_all_and_others_by_profile(self) -> None:
        machine = self.machine()
        take_in_values(machine, {"bread": {"OVEN": "a", "TRAY": 1}, "cake": {"OVEN": "a", "TRAY": True}})
        self.assertEqual(machine.envs, {"OVEN": "a"})
        self.assertEqual(machine.profiles, {"bread": {"TRAY": 1}, "cake": {"TRAY": True}})
        self.assertIs(machine.profiles["cake"]["TRAY"], True)

    def test_taking_in_never_changes_a_stated_value(self) -> None:
        machine = self.machine(envs={"OVEN": None}, profiles={"bread": {"TRAY": "old"}})
        take_in_values(machine, {"bread": {"OVEN": "new", "TRAY": "new"}, "cake": {"TRAY": "new"}})
        self.assertEqual(machine.data, {"envs": {"OVEN": None}, "profiles": {"bread": {"TRAY": "old"}, "cake": {"TRAY": "new"}}})


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
