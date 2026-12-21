"""Tests of reading a load order file and laying it over an inherited list."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.issues.issues import Issues
from baseline.profiles.load_order import LoadOrderEntry, lay_over_file, lay_over_list, read_load_order_file

# HELPERS ---------------------------------------------------------------- #


def messages(issues: Issues) -> str:
    """Join the messages of the issues for searching."""
    return "\n".join(item.message for item in issues)


def names(entries: List[LoadOrderEntry]) -> List[str]:
    """List the names of the entries in order."""
    return [entry.name for entry in entries]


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
        file = Path(self.root) / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return str(file)

    def lay(self, inherited: List[LoadOrderEntry], relative: str, data: object) -> List[LoadOrderEntry]:
        return lay_over_file(inherited, self.write(relative, data), self.home, self.issues)

    def stock(self) -> List[LoadOrderEntry]:
        """A list from the engine's own profile style file: three modules, the last one off."""
        for name in ("one", "two", "three"):
            self.module(f"modules/{name}")
        return self.lay(
            [],
            "stock/load-order.json",
            {"modules": [
                {"name": "one", "path": "../modules/one"},
                {"name": "two", "path": "../modules/two"},
                {"name": "three", "path": "../modules/three", "enabled": False},
            ]},
        )

    # Reading a file //

    def test_the_first_file_is_the_list_with_defaults_and_sources(self) -> None:
        entries = self.stock()
        self.assertEqual(names(entries), ["one", "two", "three"])
        self.assertEqual([entry.enabled for entry in entries], [True, True, False])
        self.assertEqual(entries[0].path, os.path.join(self.root, "modules", "one"))
        self.assertEqual(entries[0].sources["path"], os.path.join(self.root, "stock", "load-order.json"))
        self.assertEqual(len(self.issues), 0)

    def test_paths_resolve_from_the_file_absolute_or_home(self) -> None:
        absolute = self.module("abs")
        in_home = self.module("home/shared/till")
        relative = self.module("rel")
        entries = self.lay(
            [],
            "p/load-order.json",
            {"modules": [
                {"name": "a", "path": absolute},
                {"name": "b", "path": "~/shared/till"},
                {"name": "c", "path": "../rel"},
            ]},
        )
        self.assertEqual([entry.path for entry in entries], [absolute, in_home, relative])

    def test_a_missing_file_leaves_a_copy_of_the_list(self) -> None:
        inherited = self.stock()
        result = lay_over_file(inherited, os.path.join(self.root, "none.json"), self.home, self.issues)
        self.assertEqual(result, inherited)
        self.assertIsNot(result[0], inherited[0])
        self.assertEqual(len(self.issues), 0)

    def test_unusable_files_are_issues(self) -> None:
        self.assertIsNone(read_load_order_file(self.write("a.json", "{oops"), self.home, self.issues))
        self.assertIsNone(read_load_order_file(self.write("b.json", "[]"), self.home, self.issues))
        self.assertIsNone(read_load_order_file(self.write("c.json", {"modules": {}}), self.home, self.issues))
        self.assertEqual(len(self.issues), 3)

    def test_bad_entries_and_fields_are_reported(self) -> None:
        self.module("m")
        entries = self.lay(
            [],
            "p/load-order.json",
            {"modules": [
                5,
                {"path": "../m"},
                {"name": "ok", "path": "../m", "enabled": "yes", "after": 3},
            ]},
        )
        self.assertEqual(names(entries), ["ok"])
        self.assertTrue(entries[0].enabled)
        self.assertEqual(len(self.issues), 4)

    # Laying over //

    def test_an_entry_with_an_inherited_name_changes_only_what_it_states(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "three", "enabled": True}, {"name": "one", "enabled": False}]})
        self.assertEqual([entry.enabled for entry in result], [False, True, True])
        self.assertEqual(result[2].path, inherited[2].path)
        self.assertEqual(result[2].sources["path"], inherited[2].sources["path"])
        self.assertEqual(result[2].sources["enabled"], os.path.join(self.root, "p", "load-order.json"))
        self.assertFalse(inherited[2].enabled)
        self.assertEqual(inherited[2].sources["enabled"], os.path.join(self.root, "stock", "load-order.json"))
        self.assertEqual(len(self.issues), 0)

    def test_an_inherited_name_can_take_another_path(self) -> None:
        inherited = self.stock()
        other = self.module("other")
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "two", "path": "../other"}]})
        self.assertEqual(result[1].path, other)
        self.assertEqual(names(result), ["one", "two", "three"])

    def test_a_new_entry_goes_to_the_end_or_beside_a_name(self) -> None:
        inherited = self.stock()
        self.module("n1")
        self.module("n2")
        self.module("n3")
        result = self.lay(
            inherited,
            "p/load-order.json",
            {"modules": [
                {"name": "n1", "path": "../n1"},
                {"name": "n2", "path": "../n2", "after": "one"},
                {"name": "n3", "path": "../n3", "before": "one"},
            ]},
        )
        self.assertEqual(names(result), ["n3", "one", "n2", "two", "three", "n1"])
        self.assertEqual(len(self.issues), 0)

    def test_an_inherited_entry_moves_with_after_and_before(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "one", "after": "three"}, {"name": "three", "before": "two"}]})
        self.assertEqual(names(result), ["three", "two", "one"])
        self.assertEqual(result[0].sources["place"], os.path.join(self.root, "p", "load-order.json"))

    def test_a_target_the_list_lacks_sends_the_entry_to_the_end(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "one", "after": "ghost"}]})
        self.assertEqual(names(result), ["two", "three", "one"])
        self.assertIn("ghost", messages(self.issues))

    def test_both_after_and_before_use_after(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "one", "after": "three", "before": "two"}]})
        self.assertEqual(names(result), ["two", "three", "one"])
        self.assertEqual(len(self.issues), 1)

    def test_remove_takes_an_entry_out_and_a_missing_one_is_silent(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "two", "remove": True}, {"name": "ghost", "remove": True}]})
        self.assertEqual(names(result), ["one", "three"])
        self.assertEqual(len(self.issues), 0)

    def test_a_removed_name_can_be_introduced_again_in_the_same_file(self) -> None:
        inherited = self.stock()
        other = self.module("other")
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "one", "remove": True}, {"name": "one", "path": "../other"}]})
        self.assertEqual(names(result), ["two", "three", "one"])
        self.assertEqual(result[2].path, other)

    def test_a_name_without_a_path_that_matches_nothing_is_skipped(self) -> None:
        inherited = self.stock()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "ghost", "enabled": True}]})
        self.assertEqual(names(result), ["one", "two", "three"])
        self.assertIn("ghost", messages(self.issues))

    def test_a_path_without_a_module_file_skips_the_entry(self) -> None:
        inherited = self.stock()
        Path(self.root, "empty").mkdir()
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "new", "path": "../empty"}, {"name": "one", "path": "../empty", "enabled": False}]})
        self.assertEqual(names(result), ["one", "two", "three"])
        self.assertTrue(result[0].enabled)
        self.assertEqual(result[0].path, inherited[0].path)
        self.assertEqual(len(self.issues), 2)

    def test_a_path_that_another_entry_loads_skips_the_entry(self) -> None:
        inherited = self.stock()
        os.symlink(os.path.join(self.root, "modules", "one"), os.path.join(self.root, "link"))
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "twin", "path": "../link"}, {"name": "two", "path": "../modules/one"}]})
        self.assertEqual(names(result), ["one", "two", "three"])
        self.assertEqual(result[1].path, inherited[1].path)
        self.assertEqual(len(self.issues), 2)
        self.assertEqual(2, messages(self.issues).count("the entry one"))

    def test_two_entries_with_one_name_are_one_entry(self) -> None:
        inherited = self.stock()
        self.module("n")
        result = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "n", "path": "../n"}, {"name": "n", "enabled": False}]})
        self.assertEqual(names(result), ["one", "two", "three", "n"])
        self.assertFalse(result[3].enabled)

    def test_inherit_false_replaces_the_list(self) -> None:
        inherited = self.stock()
        self.module("n")
        result = self.lay(inherited, "p/load-order.json", {"inherit": False, "modules": [{"name": "n", "path": "../n"}, {"name": "one", "enabled": False}]})
        self.assertEqual(names(result), ["n"])
        self.assertIn("one", messages(self.issues))

    def test_files_chain_and_the_source_follows_the_last_file(self) -> None:
        inherited = self.stock()
        shared = self.lay(inherited, "p/load-order.json", {"modules": [{"name": "one", "enabled": False}]})
        local = self.lay(shared, "p/.local/load-order.json", {"modules": [{"name": "one", "enabled": True}]})
        self.assertTrue(local[0].enabled)
        self.assertEqual(local[0].sources["enabled"], os.path.join(self.root, "p", ".local", "load-order.json"))
        self.assertEqual(local[0].sources["path"], os.path.join(self.root, "stock", "load-order.json"))
        self.assertFalse(shared[0].enabled)

    def test_lay_over_list_does_not_change_the_inherited_list(self) -> None:
        inherited = self.stock()
        before = [(entry.name, entry.path, entry.enabled, dict(entry.sources)) for entry in inherited]
        order = read_load_order_file(self.write("p/load-order.json", {"modules": [{"name": "one", "remove": True}, {"name": "two", "enabled": False}]}), self.home, self.issues)
        lay_over_list(inherited, order, self.issues)
        self.assertEqual(before, [(entry.name, entry.path, entry.enabled, dict(entry.sources)) for entry in inherited])


if __name__ == "__main__":
    unittest.main()
