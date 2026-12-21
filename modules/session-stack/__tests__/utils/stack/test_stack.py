"""Tests of the script `stack`: the stack of a temporary profile on a temporary engine root, resolved by the baseline, and its refusals."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, module_text_of, write_json, write_stock_profile
from baseline.file_names import (
    ENGINE_VERSION_FILE_NAME,
    ENVS_FILE_NAME,
    LOAD_ORDER_FILE_NAME,
    LOCAL_FOLDER_NAME,
    MODULE_FILE_NAME,
    PLACES_FILE_NAME,
    PROFILE_FILE_NAME,
)
from baseline.launching.variables import BRAND_VARIABLE, PROFILE_FOLDER_VARIABLE, WIRED_FOLDER_VARIABLE
from baseline.scripts.script_output import USAGE_EXIT_CODE
from baseline.wired_folder.places import places_of
from lib.files.python_file import load_python_file
from lib.forms.settings_document import DOCUMENT_FILE_NAME, ENFORCE_KEY
from lib.options.stack_lines import HIDDEN_TEXT, NONE_TEXT
from lib.sessions.flow import FLOW_VALUE_NAME, FLOWS_CONTENT_TYPE
from lib.sessions.values import SESSION_ID_VARIABLE, set_value

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
SCRIPT = MODULE_FOLDER / "utils" / "stack" / "stack.py"
SECRET_VALUE = "do-not-print"
SESSION_ID = "session-1"
BRAND = "brandx"
OTHER_BRAND = "brandy"

# HELPERS ---------------------------------------------------------------- #


def section(output: str, title: str) -> List[str]:
    """Give the lines of one section of a printed stack, without their indent."""
    blocks = {block.splitlines()[0]: [line.strip() for line in block.splitlines()[1:]] for block in output.strip().split("\n\n")}
    return blocks[title]


# VARIABLES ---------------------------------------------------------------- #

STACK = load_python_file(SCRIPT, "session_stack_stack", once=True)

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
        self.shared_settings = self.profile / ENVS_FILE_NAME
        write_json(self.shared_settings, {"envs": {"OVEN": "hot"}})
        self.local_settings = self.profile / LOCAL_FOLDER_NAME / ENVS_FILE_NAME
        write_json(self.local_settings, {"envs": {"TOKEN": SECRET_VALUE}, "secret_envs": ["TOKEN"]})

    def make_module(self, folder: Path, options: dict, content_type: str = "") -> Path:
        """Write a module with options, and with a content-type when one is named."""
        declaration = {"name": folder.name, "options": options}
        if content_type:
            declaration["content_types"] = [{"name": content_type, "path": f"content/{content_type}", "on_demand": False, "validator": "validate.py"}]
        write_json(folder / MODULE_FILE_NAME, declaration)
        return folder

    def run_stack(self, argv: Sequence[str], environ: Dict[str, str] = None) -> Tuple[int, str, str]:
        """Run the script on the temporary engine root and give its exit code, its output, and its messages."""
        output, messages = io.StringIO(), io.StringIO()
        environ = {"HOME": str(self.home)} if environ is None else environ
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(messages):
            code = STACK.main(list(argv), environ, str(self.engine))
        return code, output.getvalue(), messages.getvalue()

    def swap_profile(self) -> Path:
        """Write a profile that loads the module that handles flows, with a default flow, and a module that is no flows module, with another default flow, and a wired folder whose session keeps a third flow."""
        swap = self.make_module(self.profile.parent.parent / "modules" / "swap", {"default_flow": ""}, FLOWS_CONTENT_TYPE)
        self.plain = self.make_module(self.profile.parent.parent / "modules" / "plain", {"default_flow": ""})
        self.swap = swap
        profile = self.profile.parent / "spring"
        write_json(profile / PROFILE_FILE_NAME, {"name": "spring"})
        write_json(profile / LOAD_ORDER_FILE_NAME, {"modules": [{"path": str(swap), "options": {"default_flow": "swap-day"}}, {"path": str(self.plain), "options": {"default_flow": "plain-day"}}]})
        self.wired = profile.parent.parent / "wired"
        places = places_of(profile, self.engine, {})
        write_json(self.wired / PLACES_FILE_NAME, places.to_dict())
        set_value(Path(places.state_folder), SESSION_ID, FLOW_VALUE_NAME, "plant-sale")
        return profile

    def test_the_stack_of_the_session_profile_shows_what_the_resolving_gives(self) -> None:
        code, output, _ = self.run_stack([], {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(self.profile)})
        self.assertEqual(code, 0)
        chain = section(output, "Profiles, from the engine's own to the launched one:")
        self.assertEqual([line.split()[0] for line in chain], ["stock", "bakery"])
        self.assertEqual(section(output, "Project's profile:"), [NONE_TEXT])
        self.assertEqual(section(output, "Modules, in load order:"), [module_text_of(self.bread)])
        skipped = section(output, "Entries that do not load:")
        self.assertEqual(len(skipped), 1)
        self.assertTrue(skipped[0].startswith(f"{self.cake}: "))
        self.assertEqual(section(output, STACK.FLOW_TITLE), [NONE_TEXT])
        self.assertEqual(section(output, STACK.AGENT_SETTINGS_TITLE), [NONE_TEXT])
        self.assertEqual(
            section(output, f"Settings of {module_text_of(self.bread)}:"),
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

    def test_the_session_value_flow_wins_over_each_default_flow_for_the_session_profile(self) -> None:
        profile = self.swap_profile()
        environ = {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(profile), WIRED_FOLDER_VARIABLE: str(self.wired), SESSION_ID_VARIABLE: SESSION_ID}
        code, output, _ = self.run_stack([], environ)
        self.assertEqual(code, 0)
        self.assertEqual(section(output, STACK.FLOW_TITLE), [STACK.session_flow_line("plant-sale")])

    def test_a_profile_given_shows_each_default_flow_with_its_module_and_never_the_session_value(self) -> None:
        profile = self.swap_profile()
        environ = {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(profile), WIRED_FOLDER_VARIABLE: str(self.wired), SESSION_ID_VARIABLE: SESSION_ID}
        code, output, _ = self.run_stack(["--profile", str(profile)], environ)
        self.assertEqual(code, 0)
        self.assertEqual(section(output, STACK.FLOW_TITLE), [STACK.default_flow_line("swap-day", module_text_of(self.swap))])

    def test_the_agent_settings_of_the_session_brand_show_with_their_module(self) -> None:
        write_json(
            self.bread / "wiring" / BRAND / DOCUMENT_FILE_NAME,
            {
                "enforce": [{"why": "a", "settings": {"permissions": {"allow": ["Read(x)"]}, "env": {"SITE": "s"}}}, {"why": "b", "settings": "no object"}],
                "ignore": [{"why": "c", "patterns": ["state"]}],
            },
        )
        write_json(self.bread / "wiring" / OTHER_BRAND / DOCUMENT_FILE_NAME, {"ignore": [{"why": "d", "patterns": ["other"]}]})
        write_json(self.cake / "wiring" / BRAND / DOCUMENT_FILE_NAME, {"ignore": [{"why": "e", "patterns": ["cake-state"]}]})
        code, output, _ = self.run_stack([], {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(self.profile), BRAND_VARIABLE: BRAND})
        self.assertEqual(code, 0)
        source = module_text_of(self.bread)
        lines = section(output, STACK.AGENT_SETTINGS_TITLE)
        self.assertEqual(lines, STACK.enforce_lines({"permissions": {"allow": ["Read(x)"]}, "env": {"SITE": "s"}}, source) + [STACK.ignore_line("state", source)])
        self.assertEqual([line.split()[1] for line in lines if line.startswith(ENFORCE_KEY)], ["env.SITE", "permissions.allow"])

    def test_a_group_the_library_reader_leaves_out_shows_no_line_and_the_valid_groups_stay(self) -> None:
        write_json(
            self.bread / "wiring" / BRAND / DOCUMENT_FILE_NAME,
            {"enforce": [{"why": "", "settings": {"bad": 1}}, {"why": "ok", "settings": {"good": 2}}], "ignore": [{"why": "x", "patterns": ["fine", 3]}]},
        )
        code, output, _ = self.run_stack([], {"HOME": str(self.home), PROFILE_FOLDER_VARIABLE: str(self.profile), BRAND_VARIABLE: BRAND})
        self.assertEqual(code, 0)
        self.assertEqual(section(output, STACK.AGENT_SETTINGS_TITLE), STACK.enforce_lines({"good": 2}, module_text_of(self.bread)))

    def test_no_profile_and_a_folder_that_is_no_profile_are_refused(self) -> None:
        for argv in ([], ["--profile", str(self.home)]):
            with self.subTest(argv=argv):
                code, output, messages = self.run_stack(argv)
                self.assertEqual((code, output), (USAGE_EXIT_CODE, ""))
                self.assertTrue(messages.strip())


if __name__ == "__main__":
    unittest.main()
