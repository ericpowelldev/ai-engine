"""Tests of the script `stack`: the stack of a temporary profile on a temporary engine root, resolved by the baseline, and its refusals."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import importlib.util
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, write_json, write_stock_profile
from baseline.file_names import ENGINE_VERSION_FILE_NAME, LOAD_ORDER_FILE_NAME, LOCAL_FOLDER_NAME, MODULE_CONFIG_FILE_NAME, MODULE_FILE_NAME, PROFILE_FILE_NAME
from baseline.launching.variables import PROFILE_FOLDER_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE
from lib.options.stack_lines import HIDDEN_TEXT, NONE_TEXT

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
SCRIPT = MODULE_FOLDER / "utils" / "stack" / "stack.py"
SECRET_VALUE = "do-not-print"

# HELPERS ---------------------------------------------------------------- #


def load_script():
    """Import the script by its path, writing no bytecode into the module's folder."""
    writes_bytecode = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("session_stack_stack", SCRIPT)
        loaded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loaded)
        return loaded
    finally:
        sys.dont_write_bytecode = writes_bytecode


def section(output: str, title: str) -> List[str]:
    """Give the lines of one section of a printed stack, without their indent."""
    blocks = {block.splitlines()[0]: [line.strip() for line in block.splitlines()[1:]] for block in output.strip().split("\n\n")}
    return blocks[title]


# VARIABLES ---------------------------------------------------------------- #

STACK = load_script()

# CORE - TESTS ---------------------------------------------------------------- #


class StackTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        self.home = root / "home"
        self.home.mkdir()
        self.engine = root / "engine"
        self.engine.mkdir()
        shutil.copy(ENGINE_SOURCE_ROOT / ENGINE_VERSION_FILE_NAME, self.engine / ENGINE_VERSION_FILE_NAME)
        self.bread = self.make_module(root / "modules" / "bread", {"count": 1, "loaf": {"size": "md"}})
        self.cake = self.make_module(root / "modules" / "cake", {})
        self.stock = write_stock_profile(self.engine, [str(self.bread)])
        self.profile = root / "profiles" / "bakery"
        write_json(self.profile / PROFILE_FILE_NAME, {"name": "bakery"})
        self.order = self.profile / LOAD_ORDER_FILE_NAME
        write_json(self.order, {"modules": [{"path": str(self.cake), "enabled": False}, {"path": str(self.bread), "options": {"count": 2, "crust": "thick"}}]})
        self.shared_settings = self.profile / MODULE_CONFIG_FILE_NAME
        write_json(self.shared_settings, {"envs": {"OVEN": "hot"}})
        self.local_settings = self.profile / LOCAL_FOLDER_NAME / MODULE_CONFIG_FILE_NAME
        write_json(self.local_settings, {"envs": {"TOKEN": SECRET_VALUE}, "secret_envs": ["TOKEN"]})

    def make_module(self, folder: Path, options: dict) -> Path:
        """Write a module with options."""
        write_json(folder / MODULE_FILE_NAME, {"name": folder.name, "options": options})
        return folder

    def run_stack(self, argv: Sequence[str], environ: Dict[str, str] = None) -> Tuple[int, str, str]:
        """Run the script on the temporary engine root and give its exit code, its output, and its messages."""
        output, messages = io.StringIO(), io.StringIO()
        environ = {"HOME": str(self.home)} if environ is None else environ
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(messages):
            code = STACK.main(list(argv), environ, str(self.engine))
        return code, output.getvalue(), messages.getvalue()

    def test_the_stack_of_the_session_profile_shows_what_the_resolving_gives(self) -> None:
        code, output, _ = self.run_stack([], {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(self.profile)})
        self.assertEqual(code, 0)
        chain = section(output, "Profiles, from the engine's own to the launched one:")
        self.assertEqual([line.split()[0] for line in chain], ["stock", "bakery"])
        self.assertEqual(section(output, "Project's profile:"), [NONE_TEXT])
        self.assertEqual(section(output, "Modules, in load order:"), [f"bread  [{self.bread}]"])
        skipped = section(output, "Entries that do not load:")
        self.assertEqual(len(skipped), 1)
        self.assertTrue(skipped[0].startswith(f"{self.cake}: "))
        self.assertEqual(
            section(output, "Settings of bread:"),
            [
                f"count = 2  [{self.order}]",
                f'crust = "thick"  [{self.order}]',
                f'loaf.size = "md"  [{self.bread / MODULE_FILE_NAME}]',
            ],
        )
        self.assertEqual(section(output, "Envs:"), [f'OVEN = "hot"  [{self.shared_settings}]', f"TOKEN = {HIDDEN_TEXT}  [{self.local_settings}]"])
        self.assertNotIn(SECRET_VALUE, output)
        issues = section(output, "Issues of resolving:")
        self.assertEqual(len(issues), 1)
        self.assertIn("crust", issues[0])

    def test_a_profile_given_wins_over_the_session_profile(self) -> None:
        other = self.profile.parent / "other"
        write_json(other / PROFILE_FILE_NAME, {"name": "other"})
        code, output, _ = self.run_stack(["--profile", str(other)], {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(self.profile)})
        self.assertEqual(code, 0)
        self.assertEqual([line.split()[0] for line in section(output, "Profiles, from the engine's own to the launched one:")], ["stock", "other"])

    def test_no_profile_and_a_folder_that_is_no_profile_are_refused(self) -> None:
        for argv in ([], ["--profile", str(self.home)]):
            with self.subTest(argv=argv):
                code, output, messages = self.run_stack(argv)
                self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
                self.assertTrue(messages.strip())


if __name__ == "__main__":
    unittest.main()
