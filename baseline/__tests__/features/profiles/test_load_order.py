"""Tests of reading a load order file and laying it over an inherited list."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.issues.issues import Issues
from baseline.features.profiles.load_order import LoadOrderEntry, lay_over_list, read_load_order_file
from baseline.features.profiles.profile_file import ENGINE_PATH_PREFIX

# HELPERS ---------------------------------------------------------------- #


def messages(issues: Issues) -> str:
    """Join the messages of the issues for searching."""
    return "\n".join(item.message for item in issues)


def folders(entries: List[LoadOrderEntry]) -> List[str]:
    """List the final names of the entries' folders in order."""
    return [os.path.basename(entry.path) for entry in entries]


# CORE - LOAD ORDER TESTS ---------------------------------------------------------------- #


class LoadOrderTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = os.path.abspath(self._temp.name)
        self.home = os.path.join(self.root, "home")
        self.issues = Issues()

    def module(self, relative: str) -> str:
        """Make a folder with a module.json and give its path."""
        folder = Path(self.root) / relative
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "module.json").write_text("{}", encoding="utf-8")
        return str(folder)

    def write(self, relative: str, data: object) -> str:
        """Write a file under the temporary root and give its path."""
        file = Path(self.root) / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return str(file)

    def lay(self, inherited: List[LoadOrderEntry], relative: str, data: object) -> List[LoadOrderEntry]:
        """Lay a file over a list, the temporary root standing as the engine's folder."""
        order = read_load_order_file(self.write(relative, data), self.home, self.root, self.issues)
        return lay_over_list(inherited, order, self.issues)

    def stock(self) -> List[LoadOrderEntry]:
        """A list from the engine's own profile style file: three modules, the last one off."""
        for name in ("one", "two", "three"):
            self.module(f"modules/{name}")
        return self.lay(
            [],
            "stock/load-order.json",
            {"modules": [
                {"path": "../modules/one"},
                {"path": "../modules/two"},
                {"path": "../modules/three", "enabled": False},
            ]},
        )

    # Reading a file //

    def test_the_first_file_is_the_list_with_defaults_and_sources(self) -> None:
        entries = self.stock()
        self.assertEqual(folders(entries), ["one", "two", "three"])
        self.assertEqual([entry.enabled for entry in entries], [True, True, False])
        self.assertEqual(entries[0].path, os.path.join(self.root, "modules", "one"))
        self.assertEqual(entries[0].sources["path"], os.path.join(self.root, "stock", "load-order.json"))
        self.assertEqual(len(self.issues), 0)

    def test_paths_resolve_from_the_file_absolute_home_or_engine(self) -> None:
        absolute = self.module("abs")
        in_home = self.module("home/shared/till")
        relative = self.module("rel")
        engine = self.module("engine-mod")
        entries = self.lay(
            [],
            "p/load-order.json",
            {"modules": [
                {"path": absolute},
                {"path": "~/shared/till"},
                {"path": "../rel"},
                {"path": ENGINE_PATH_PREFIX + "engine-mod"},
            ]},
        )
        self.assertEqual([entry.path for entry in entries], [absolute, in_home, relative, engine])

    def test_a_missing_file_gives_no_order_and_no_issue(self) -> None:
        self.assertIsNone(read_load_order_file(os.path.join(self.root, "none.json"), self.home, self.root, self.issues))
        self.assertEqual(len(self.issues), 0)

    def test_unusable_files_are_issues(self) -> None:
        self.assertIsNone(read_load_order_file(self.write("a.json", "{oops"), self.home, self.root, self.issues))
        self.assertIsNone(read_load_order_file(self.write("b.json", "[]"), self.home, self.root, self.issues))
        self.assertIsNone(read_load_order_file(self.write("c.json", {"modules": {}}), self.home, self.root, self.issues))
        self.assertEqual(len(self.issues), 3)

    def test_bad_entries_and_fields_are_reported(self) -> None:
        self.module("m")
        entries = self.lay(
            [],
            "p/load-order.json",
            {"modules": [
                5,
                {"enabled": True},
                {"path": 7},
                {"path": "../m", "enabled": "yes", "after": 3, "options": []},
            ]},
        )
        self.assertEqual(folders(entries), ["m"])
        self.assertTrue(entries[0].enabled)
        self.assertEqual(entries[0].option_layers, [])
        # The two entries with no path give the same issue, which is kept once.
        self.assertEqual(len(self.issues), 5)

    # Laying over //

    def test_an_entry_for_a_listed_folder_changes_only_what_it_states(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../modules/three", "enabled": True}, {"path": "../modules/one", "enabled": False}]})
        self.assertEqual([entry.enabled for entry in result], [False, True, True])
        self.assertEqual(result[2].path, inherited[2].path)
        self.assertEqual(result[2].sources["path"], inherited[2].sources["path"])
        self.assertEqual(result[2].sources["enabled"], os.path.join(self.root, "p", "load-order.json"))
        self.assertFalse(inherited[2].enabled)
        self.assertEqual(inherited[2].sources["enabled"], os.path.join(self.root, "stock", "load-order.json"))
        self.assertEqual(len(self.issues), 0)

    def test_two_paths_that_reach_one_folder_are_one_module(self) -> None:
        inherited = self.stock()
        os.symlink(os.path.join(self.root, "modules", "one"), os.path.join(self.root, "link"))
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../link", "enabled": False}]})
        self.assertEqual(folders(result), ["one", "two", "three"])
        self.assertFalse(result[0].enabled)
        self.assertEqual(result[0].path, inherited[0].path)
        self.assertEqual(len(self.issues), 0)

    def test_an_engine_path_and_a_relative_path_to_one_folder_are_one_module(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": ENGINE_PATH_PREFIX + "modules/two", "enabled": False}]})
        self.assertEqual(len(result), 3)
        self.assertFalse(result[1].enabled)
        self.assertEqual(len(self.issues), 0)

    def test_a_new_entry_goes_to_the_end_or_beside_a_path(self) -> None:
        inherited = self.stock()
        self.module("n1")
        self.module("n2")
        self.module("n3")
        result = self.lay(
            inherited,
            "p/load-order.json",
            {"modules": [
                {"path": "../n1"},
                {"path": "../n2", "after": "../modules/one"},
                {"path": "../n3", "before": "../modules/one"},
            ]},
        )
        self.assertEqual(folders(result), ["n3", "one", "n2", "two", "three", "n1"])
        self.assertEqual(len(self.issues), 0)

    def test_a_listed_entry_moves_with_after_and_before(self) -> None:
        inherited = self.stock()
        result = self.lay(
            inherited,
            "p/load-order.json",
            {"modules": [{"path": "../modules/one", "after": "../modules/three"}, {"path": "../modules/three", "before": "../modules/two"}]},
        )
        self.assertEqual(folders(result), ["three", "two", "one"])
        self.assertEqual(result[0].sources["place"], os.path.join(self.root, "p", "load-order.json"))

    def test_a_target_the_list_lacks_sends_the_entry_to_the_end(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../modules/one", "after": "../ghost"}]})
        self.assertEqual(folders(result), ["two", "three", "one"])
        self.assertIn("../ghost", messages(self.issues))

    def test_a_target_that_is_the_entry_itself_sends_it_to_the_end(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../modules/one", "before": "../modules/one"}]})
        self.assertEqual(folders(result), ["two", "three", "one"])
        self.assertEqual(len(self.issues), 1)

    def test_both_after_and_before_use_after(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../modules/one", "after": "../modules/three", "before": "../modules/two"}]})
        self.assertEqual(folders(result), ["two", "three", "one"])
        self.assertEqual(len(self.issues), 1)

    def test_remove_takes_an_entry_out_and_a_missing_one_is_silent(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../modules/two", "remove": True}, {"path": "../ghost", "remove": True}]})
        self.assertEqual(folders(result), ["one", "three"])
        self.assertEqual(len(self.issues), 0)

    def test_a_removed_folder_can_be_introduced_again_in_the_same_file(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../modules/one", "remove": True}, {"path": "../modules/one"}]})
        self.assertEqual(folders(result), ["two", "three", "one"])
        self.assertEqual(len(self.issues), 0)

    def test_a_path_without_a_module_file_skips_the_entry(self) -> None:
        inherited = self.stock()
        Path(self.root, "empty").mkdir()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../empty"}]})
        self.assertEqual(folders(result), ["one", "two", "three"])
        self.assertEqual(len(self.issues), 1)
        self.assertIn("../empty", messages(self.issues))

    def test_one_path_twice_in_one_file_is_laid_over_with_an_issue(self) -> None:
        inherited = self.stock()
        self.module("n")
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../n"}, {"path": "../n", "enabled": False}]})
        self.assertEqual(folders(result), ["one", "two", "three", "n"])
        self.assertFalse(result[3].enabled)
        self.assertEqual(len(self.issues), 1)
        self.assertIn("../n", messages(self.issues))

    def test_one_path_in_a_later_file_is_laid_over_silently(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../modules/one", "enabled": False}]})
        self.assertFalse(result[0].enabled)
        self.assertEqual(len(self.issues), 0)

    def test_options_of_each_file_are_kept_as_layers_in_order(self) -> None:
        inherited = self.stock()
        shared = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../modules/one", "options": {"size": 2}}]})
        local = self.lay(shared, "p/.local/load-order.json", {"modules": [{"path": "../../modules/one", "options": {"size": 3}}]})
        shared_file = os.path.join(self.root, "p", "load-order.json")
        local_file = os.path.join(self.root, "p", ".local", "load-order.json")
        self.assertEqual(local[0].option_layers, [(shared_file, {"size": 2}), (local_file, {"size": 3})])
        self.assertEqual(len(shared[0].option_layers), 1)

    def test_inherit_false_replaces_the_list(self) -> None:
        inherited = self.stock()
        self.module("n")
        result = self.lay(inherited, "p/load-order.json", {"inherit": False, "modules": [{"path": "../n"}, {"path": "../modules/one", "enabled": False}]})
        self.assertEqual(folders(result), ["n", "one"])
        self.assertFalse(result[1].enabled)
        self.assertEqual(len(self.issues), 0)

    def test_files_chain_and_the_source_follows_the_last_file(self) -> None:
        inherited = self.stock()
        shared = self.lay(inherited, "p/load-order.json", {"modules": [{"path": "../modules/one", "enabled": False}]})
        local = self.lay(shared, "p/.local/load-order.json", {"modules": [{"path": "../../modules/one", "enabled": True}]})
        self.assertTrue(local[0].enabled)
        self.assertEqual(local[0].sources["enabled"], os.path.join(self.root, "p", ".local", "load-order.json"))
        self.assertEqual(local[0].sources["path"], os.path.join(self.root, "stock", "load-order.json"))
        self.assertFalse(shared[0].enabled)

    def test_lay_over_list_does_not_change_the_inherited_list(self) -> None:
        inherited = self.stock()
        before = [(entry.path, entry.enabled, list(entry.option_layers), dict(entry.sources)) for entry in inherited]
        order = read_load_order_file(
            self.write(
                "p/load-order.json",
                {"modules": [{"path": "../modules/one", "remove": True}, {"path": "../modules/two", "enabled": False}, {"path": "../modules/three", "options": {"a": 1}}]},
            ),
            self.home,
            self.root,
            self.issues,
        )
        lay_over_list(inherited, order, self.issues)
        self.assertEqual(before, [(entry.path, entry.enabled, list(entry.option_layers), dict(entry.sources)) for entry in inherited])


if __name__ == "__main__":
    unittest.main()
