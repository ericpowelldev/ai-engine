"""Tests of printing a profile's resolved load order: the entries in order, whether each loads, the file of each field and of each option, the skipped entries, and a project's profile."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional

from baseline.__tests__.engine_test_helpers import write_json
from baseline.file_names import ENGINE_VERSION_FILE_NAME
from baseline.issues.issues import module_text
from baseline.profiles.load_order import FIELD_OPTIONS
from baseline.profiles.resolve import REASON_NO_MODULE, REASON_OFF, REASON_UNREADABLE
from baseline.scripts.load_order import INDENT, SCRIPT_NAME, main, parse_arguments
from baseline.scripts.script_output import FAILURE_EXIT_CODE, USAGE_EXIT_CODE

# HELPERS ---------------------------------------------------------------- #


def module_order(name: str) -> dict:
    """Give an entry that introduces a module of the temporary root's modules folder."""
    return {"path": f"../../modules/{name}"}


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
        write_json(os.path.join(cls.stock, "load-order.json"), {"modules": [{"path": "../../../modules/flour"}]})
        for name in ("flour", "baker", "shop-tools"):
            write_json(os.path.join(cls.root, "modules", name, "module.json"), {"name": f"The {name}"})
        os.makedirs(os.path.join(cls.root, "modules", "cracked"))
        Path(cls.root, "modules", "cracked", "module.json").write_text("[]", encoding="utf-8")
        os.makedirs(os.path.join(cls.root, "modules", "empty"))
        cls.profile = os.path.join(cls.root, "profiles", "bakery")
        write_json(os.path.join(cls.profile, "profile.json"), {"name": "bakery"})
        cls.shared_order = os.path.join(cls.profile, "load-order.json")
        write_json(cls.shared_order, {"modules": [module_order("baker"), {"enabled": True}, module_order("empty"), module_order("cracked")]})
        cls.local_order = os.path.join(cls.profile, ".local", "load-order.json")
        write_json(cls.local_order, {"modules": [{"path": "../../../modules/flour", "enabled": False}]})
        cls.project = os.path.join(cls.root, "projects", "shop", ".profile")
        write_json(os.path.join(cls.project, "profile.json"), {})
        write_json(os.path.join(cls.project, "load-order.json"), {"modules": [{"path": "../../../modules/shop-tools", "options": {}}]})

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temp.cleanup()

    def printed(self, argv: List[str], expected_code: int = 0) -> str:
        """Run the script's main with the temporary engine root and home, and give what it printed."""
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(expected_code, main(argv, {"HOME": self.home}, self.engine))
        return output.getvalue()

    def entry_block(self, text: str, folder_name: str) -> Optional[List[str]]:
        """Give the four lines of one entry: its heading, its path, its enabled flag, and its place."""
        lines = text.splitlines()
        for index, line in enumerate(lines):
            if line[:1].isdigit() and (f"/{folder_name} (" in line or f"/{folder_name}," in line):
                return lines[index : index + 4]
        return None

    def test_each_entry_in_order_with_its_folder_label_state_and_the_file_of_each_field(self) -> None:
        text = self.printed(["--profile", self.profile])
        headings = [line for line in text.splitlines() if line[:1].isdigit()]
        for heading, folder_name in zip(headings, ("flour", "baker", "cracked")):
            self.assertIn(f"/{folder_name}", heading)
        self.assertEqual(3, len(headings))
        flour = self.entry_block(text, "flour")
        self.assertIn(REASON_OFF, flour[0])
        self.assertNotIn("The flour", flour[0])
        self.assertIn(os.path.join(self.stock, "load-order.json"), flour[1])
        self.assertIn(os.path.join(self.root, "modules", "flour"), flour[1])
        self.assertIn(self.local_order, flour[2])
        baker = self.entry_block(text, "baker")
        self.assertIn(module_text(os.path.join(self.root, "modules", "baker"), "The baker"), baker[0])
        self.assertIn(", loads", baker[0])
        self.assertTrue(all(self.shared_order in line for line in baker[1:]))
        self.assertIn(REASON_UNREADABLE, self.entry_block(text, "cracked")[0])

    def test_the_skipped_entries_with_their_reasons_and_the_warnings(self) -> None:
        text = self.printed(["--profile", self.profile])
        skipped = text.split("Skipped entries:")[1].split("Warnings:")[0]
        empty = next(line for line in skipped.splitlines() if "/empty" in line)
        self.assertIn(REASON_NO_MODULE, empty)
        self.assertIn(self.shared_order, empty)
        warnings = text.split("Warnings:")[1].splitlines()
        self.assertEqual(2, len([line for line in warnings if self.shared_order in line]))

    def test_an_option_a_load_order_sets_is_printed_with_its_file(self) -> None:
        write_json(os.path.join(self.root, "modules", "oven", "module.json"), {"name": "oven", "options": {"crust": "thin"}})
        second = os.path.join(self.root, "profiles", "bakery-two")
        write_json(os.path.join(second, "profile.json"), {"name": "bakery-two"})
        write_json(os.path.join(second, "load-order.json"), {"modules": [{"path": "../../modules/oven", "options": {"crust": "thick"}}]})
        text = self.printed(["--profile", second])
        prefix = INDENT + FIELD_OPTIONS + ".crust = "
        crust = [line for line in text.splitlines() if line.startswith(prefix)]
        self.assertEqual(1, len(crust))
        self.assertIn(os.path.join(second, "load-order.json"), crust[0])
        options_lines = [line for line in text.splitlines() if line.startswith(INDENT + FIELD_OPTIONS + ".")]
        self.assertFalse(any(os.path.join(self.root, "modules", "oven", "module.json") in line for line in options_lines))

    def test_a_project_profile_is_laid_over_last(self) -> None:
        text = self.printed(["--profile", self.profile, "--project-profile", self.project])
        self.assertIn(self.project, text.splitlines()[1])
        heading = next(line for line in text.splitlines() if line.startswith("4. "))
        self.assertIn(os.path.join(self.root, "modules", "shop-tools"), heading)
        self.assertIn(", loads", heading)
        self.assertIsNone(self.entry_block(self.printed(["--profile", self.profile]), "shop-tools"))

    def test_a_folder_that_is_no_profile_prints_nothing_and_gives_the_usage_code(self) -> None:
        self.assertEqual("", self.printed(["--profile", self.home], FAILURE_EXIT_CODE))

    def test_an_abbreviated_option_is_refused_and_the_usage_names_the_entry_script(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as refused:
            parse_arguments(["--prof", "x"])
        self.assertEqual(refused.exception.code, USAGE_EXIT_CODE)
        self.assertTrue(stderr.getvalue().startswith(f"usage: engine.py {SCRIPT_NAME}"))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
