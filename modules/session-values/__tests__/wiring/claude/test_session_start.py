"""Tests of the start of a Claude session: the script `session-start` as the handed hook runs it through the entry script of a temporary engine root, the script's edge cases, and a wiring run of a temporary profile that loads this module and the brand's agent module."""

# IMPORTS ---------------------------------------------------------------- #

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Dict

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, link_engine_parts, wire_temporary_profile, wiring_file, write_json, write_stock_profile
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    LIB_FOLDER_NAME,
    PLACES_FILE_NAME,
    PROFILE_FILE_NAME,
    WIRING_LOG_FILE_NAME,
)
from baseline.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.wired_folder.places import places_of
from lib.names.names import path_key
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME
from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
MODULE_NAME = path_key(MODULE_FOLDER)
SETTINGS_FILE_NAME = "settings.json"
SESSION_ID = "session-1"
TIMEOUT_SECONDS = 30

# VARIABLES ---------------------------------------------------------------- #

SESSION_START = wiring_file(MODULE_FOLDER, BRAND, "session_start")
SESSION_START_HOOK = wiring_file(MODULE_FOLDER, BRAND, "session_start_hook")

# CORE - TESTS ---------------------------------------------------------------- #


class SessionStartTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))
        self.home = self.root / "home"
        self.home.mkdir()
        self.engine = self.root / "engine"
        self.wired = self.root / "wired"
        places = places_of(self.root / "profile", self.engine, {MODULE_NAME: MODULE_FOLDER})
        write_json(self.wired / PLACES_FILE_NAME, places.to_dict())
        self.state = Path(places.state_folder)
        self.env_file = self.root / "env.sh"

    # The Hook Through The Entry Script //

    def test_the_handed_hook_exports_the_identifier_and_makes_the_session_folder_through_the_entry_script(self) -> None:
        engine = link_engine_parts(self.engine, (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, ENTRY_SCRIPT_FILE_NAME))
        write_stock_profile(engine)
        write_json(self.root / "profile" / PROFILE_FILE_NAME, {"brands": [BRAND]})
        write_json(self.wired / WIRING_LOG_FILE_NAME, {"brand": BRAND})
        hook = SESSION_START_HOOK.session_start_hook(str(engine), str(self.wired), str(MODULE_FOLDER))
        environment = {
            "HOME": str(self.home),
            "PATH": os.environ.get("PATH", ""),
            "PYTHONDONTWRITEBYTECODE": "1",
            SESSION_START.ENV_FILE_VARIABLE: str(self.env_file),
        }
        done = subprocess.run(
            ["bash", "-c", hook["hooks"][0]["command"]],
            input=json.dumps({SESSION_START.SESSION_ID_KEY: SESSION_ID, "source": "startup"}),
            capture_output=True,
            text=True,
            env=environment,
            timeout=TIMEOUT_SECONDS,
        )
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))
        self.assertTrue((self.state / SESSION_ID).is_dir())
        read_back = subprocess.run(
            ["bash", "-c", f'. "{self.env_file}"; printf "%s" "${SESSION_ID_VARIABLE}"'],
            capture_output=True,
            text=True,
            env={"PATH": os.environ.get("PATH", "")},
            timeout=TIMEOUT_SECONDS,
        )
        self.assertEqual(read_back.stdout, SESSION_ID)

    # The Script's Edge Cases //

    def run_main(self, event_text: str, environ: Dict[str, str]) -> int:
        """Run the script's main in a session of the test's wired folder, whose places name the test's state folder."""
        return SESSION_START.main({WIRED_FOLDER_VARIABLE: str(self.wired), **environ}, event_text)

    def test_an_event_without_a_valid_identifier_writes_nothing(self) -> None:
        environ = {SESSION_START.ENV_FILE_VARIABLE: str(self.env_file)}
        for event_text in ("not json", json.dumps(["a list"]), json.dumps({SESSION_START.SESSION_ID_KEY: "../escape"}), json.dumps({})):
            self.assertEqual(self.run_main(event_text, environ), 0)
        self.assertFalse(self.env_file.exists())
        self.assertFalse(self.state.exists())

    def test_without_a_file_of_exports_the_folder_is_still_made_and_an_existing_one_is_kept(self) -> None:
        kept = self.state / SESSION_ID / "kept.txt"
        kept.parent.mkdir(parents=True)
        kept.write_text("kept", encoding="utf-8")
        self.assertEqual(self.run_main(json.dumps({SESSION_START.SESSION_ID_KEY: SESSION_ID}), {}), 0)
        self.assertEqual(kept.read_text(encoding="utf-8"), "kept")
        self.assertFalse(self.env_file.exists())

    def test_a_file_of_exports_that_cannot_be_written_still_exits_zero(self) -> None:
        environ = {SESSION_START.ENV_FILE_VARIABLE: str(self.root / "missing" / "env.sh")}
        self.assertEqual(self.run_main(json.dumps({SESSION_START.SESSION_ID_KEY: SESSION_ID}), environ), 0)
        self.assertTrue((self.state / SESSION_ID).is_dir())

    # The Wiring Run //

    def test_a_wiring_run_with_the_agent_module_has_no_issue_and_writes_the_hook(self) -> None:
        wiring = wire_temporary_profile(self.root, BRAND, [LoadedModule(MODULE_FOLDER), LoadedModule(agent_module_folder(BRAND))], profile_name="bakery")
        engine, result = wiring.engine, wiring.result
        self.assertEqual(result.issues.as_dicts(), [])
        settings = json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        expected = SESSION_START_HOOK.session_values_settings(str(engine), str(result.wired_folder), str(MODULE_FOLDER))
        event = SESSION_START_HOOK.SESSION_START_EVENT
        self.assertIn(expected["hooks"][event][0], settings["hooks"][event])


if __name__ == "__main__":
    unittest.main()
