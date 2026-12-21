"""Tests of printing a profile's resolved load order: the entries in order, whether each loads, the file of each field, the skipped entries, and a project's profile."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import ENGINE_VERSION_FILE_NAME
from baseline.profiles.resolve import REASON_NO_MODULE, REASON_NO_PATH, REASON_OFF, REASON_UNREADABLE
from baseline.scripts.load_order import main
from baseline.scripts.script_output import USAGE_EXIT_CODE

# HELPERS ---------------------------------------------------------------- #


def module_order(name: str) -> dict:
    """Give an entry that introduces a module of the temporary root's modules folder."""
    return {"name": name, "path": f"../../modules/{name}"}


# CORE - LOAD ORDER SCRIPT TESTS ---------------------------------------------------------------- #


class LoadOrderScriptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temp = tempfile.TemporaryDirectory()
        cls.root = os.path.abspath(cls._temp.name)
        cls.home = os.path.join(cls.root, "home")
        os.makedirs(cls.home)
        cls.engine = os.path.join(cls.root, "engine")
        write_json(os.path.join(cls.engine, ENGINE_VERSION_FILE_NAME), {"version": "1.0.0"})
        cls.stock = os.path.join(cls.engine, "profiles", "stock")
        write_json(os.path.join(cls.stock, "profile.json"), {"name": "stock"})
        write_json(os.path.join(cls.stock, "load-order.json"), {"modules": [{"name": "flour", "path": "../../../modules/flour"}]})
        for name in ("flour", "baker", "shop-tools"):
            write_json(os.path.join(cls.root, "modules", name, "module.json"), {"name": name})
        os.makedirs(os.path.join(cls.root, "modules", "cracked"))
        Path(cls.root, "modules", "cracked", "module.json").write_text("[]", encoding="utf-8")
        os.makedirs(os.path.join(cls.root, "modules", "empty"))
        cls.profile = os.path.join(cls.root, "profiles", "bakery")
        write_json(os.path.join(cls.profile, "profile.json"), {"name": "bakery"})
        cls.shared_order = os.path.join(cls.profile, "load-order.json")
        write_json(cls.shared_order, {"modules": [module_order("baker"), {"name": "ghost"}, module_order("empty"), module_order("cracked")]})
        cls.local_order = os.path.join(cls.profile, ".local", "load-order.json")
        write_json(cls.local_order, {"modules": [{"name": "flour", "enabled": False}]})
        cls.project = os.path.join(cls.root, "projects", "shop", ".profile")
        write_json(os.path.join(cls.project, "profile.json"), {})
        write_json(os.path.join(cls.project, "load-order.json"), {"modules": [{"name": "shop-tools", "path": "../../../modules/shop-tools"}]})

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temp.cleanup()

    def printed(self, argv: List[str], expected_code: int = 0) -> str:
        """Run the script's main with the temporary engine root and home, and give what it printed."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(expected_code, main(argv, {"HOME": self.home}, self.engine))
        return output.getvalue()

    def entry_block(self, text: str, name: str) -> Optional[List[str]]:
        """Give the lines of one entry: its heading and its field lines."""
        lines = text.splitlines()
        for index, line in enumerate(lines):
            if line.split(" ", 2)[1:2] == [name] and line[0].isdigit():
                return lines[index : index + 5]
        return None

    def test_each_entry_in_order_with_whether_it_loads_and_the_file_of_each_field(self) -> None:
        text = self.printed(["--profile", self.profile])
        headings = [line for line in text.splitlines() if line[:1].isdigit()]
        self.assertEqual(["1. flour", "2. baker", "3. cracked"], [" ".join(line.split(" ")[:2]) for line in headings])
        flour = self.entry_block(text, "flour")
        self.assertIn(REASON_OFF, flour[0])
        self.assertIn(os.path.join(self.stock, "load-order.json"), flour[2])
        self.assertIn(os.path.join(self.root, "modules", "flour"), flour[2])
        self.assertIn(self.local_order, flour[3])
        baker = self.entry_block(text, "baker")
        self.assertIn("(loads)", baker[0])
        self.assertTrue(all(self.shared_order in line for line in baker[1:]))
        self.assertIn(REASON_UNREADABLE, self.entry_block(text, "cracked")[0])

    def test_the_skipped_entries_with_their_reasons_and_the_warnings(self) -> None:
        text = self.printed(["--profile", self.profile])
        skipped = text.split("Skipped entries:")[1].split("Warnings:")[0]
        ghost = next(line for line in skipped.splitlines() if " ghost" in line)
        self.assertIn(REASON_NO_PATH, ghost)
        self.assertIn(self.shared_order, ghost)
        self.assertIn(REASON_NO_MODULE, next(line for line in skipped.splitlines() if " empty" in line))
        self.assertIn("Warnings:", text)

    def test_a_project_profile_is_laid_over_last(self) -> None:
        text = self.printed(["--profile", self.profile, "--project-profile", self.project])
        self.assertIn(self.project, text.splitlines()[1])
        self.assertIn("4. shop-tools (loads)", text)
        self.assertIsNone(self.entry_block(self.printed(["--profile", self.profile]), "shop-tools"))

    def test_a_folder_that_is_no_profile_prints_nothing_and_gives_the_usage_code(self) -> None:
        self.assertEqual("", self.printed(["--profile", self.home], USAGE_EXIT_CODE))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
