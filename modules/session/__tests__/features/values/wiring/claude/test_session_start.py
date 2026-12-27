"""Tests of the start of a Claude session: the script `session-start` as the handed hook runs it through the entry script of a temporary engine root, the script's edge cases, and a wiring run of a temporary profile that loads this module and the brand's agent module."""

# IMPORTS ---------------------------------------------------------------- #

import contextlib
import io
import itertools
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Tuple
from unittest import mock

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, link_engine_parts, wire_temporary_profile, wiring_file, write_json, write_stock_profile
from baseline.file_names import (
    BASELINE_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    LIB_FOLDER_NAME,
    PLACES_PATH,
    PROFILE_FILE_NAME,
    WIRING_LOG_PATH,
)
from baseline.features.launching.variables import WIRED_FOLDER_VARIABLE
from baseline.features.modules.declaration import FEATURES_KEY
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import places_of
from lib.names.names import path_key
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME
from lib.sessions.folders import find_session_folder, make_session_folder
from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
WIRING_FOLDER = MODULE_FOLDER / "features" / "values" / "wiring" / "claude"
BRAND = WIRING_FOLDER.name
MODULE_NAME = path_key(MODULE_FOLDER)
SETTINGS_FILE_NAME = "settings.json"
SESSION_ID = "session-1"
DEFAULT_UNUSED_DAYS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]["cleanup"]["unused_days"]
TIMEOUT_SECONDS = 30

# VARIABLES ---------------------------------------------------------------- #

SESSION_START = wiring_file(MODULE_FOLDER, "values", BRAND, "session_start")
SESSION_START_HOOK = wiring_file(MODULE_FOLDER, "values", BRAND, "session_start_hook")
SESSION_ORIGIN = import_module_file(MODULE_FOLDER / "features" / "values" / "session_origin.py")
VALUES_ONLY = (SESSION_START_HOOK.VALUES_FEATURE,)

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
        write_json(self.wired / PLACES_PATH, places.to_dict())
        self.sessions = Path(places.sessions_folder)
        self.env_file = self.root / "env.sh"

    # The Hook Through The Entry Script //

    def test_the_handed_hook_exports_the_identifier_and_makes_the_session_folder_through_the_entry_script(self) -> None:
        engine = link_engine_parts(self.engine, (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, ENTRY_SCRIPT_FILE_NAME))
        write_stock_profile(engine)
        write_json(self.root / "profile" / PROFILE_FILE_NAME, {})
        write_json(self.wired / WIRING_LOG_PATH, {"brand": BRAND})
        unused = make_session_folder(self.sessions, "unused", 0)
        features = (SESSION_START_HOOK.VALUES_FEATURE, SESSION_START_HOOK.CLEANUP_FEATURE)
        hook = SESSION_START_HOOK.session_start_hook(str(engine), str(self.wired), str(MODULE_FOLDER), features, DEFAULT_UNUSED_DAYS)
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
        folder = find_session_folder(self.sessions, SESSION_ID)
        self.assertEqual(sorted(path.name for path in folder.iterdir()), ["used"])
        self.assertFalse(unused.exists())
        read_back = subprocess.run(
            ["bash", "-c", f'. "{self.env_file}"; printf "%s" "${SESSION_ID_VARIABLE}"'],
            capture_output=True,
            text=True,
            env={"PATH": os.environ.get("PATH", "")},
            timeout=TIMEOUT_SECONDS,
        )
        self.assertEqual(read_back.stdout, SESSION_ID)

    def test_the_handed_hook_does_not_fail_when_the_engine_is_gone(self) -> None:
        hook = SESSION_START_HOOK.session_start_hook(str(self.root / "moved-engine"), str(self.wired), str(MODULE_FOLDER), VALUES_ONLY)
        done = subprocess.run(["bash", "-c", hook["hooks"][0]["command"]], input="{}", capture_output=True, text=True, timeout=TIMEOUT_SECONDS)
        self.assertEqual((done.returncode, done.stdout), (0, ""))
        self.assertEqual(done.stderr, "")

    # The Script's Edge Cases //

    def run_main(self, event_text: str, environ: Dict[str, str]) -> int:
        """Run the script's main in a session of the test's wired folder, whose places name the test's sessions folder."""
        return SESSION_START.main(VALUES_ONLY, {WIRED_FOLDER_VARIABLE: str(self.wired), **environ}, event_text)

    def test_an_event_without_a_valid_identifier_writes_nothing(self) -> None:
        environ = {SESSION_START.ENV_FILE_VARIABLE: str(self.env_file)}
        for event_text in ("not json", json.dumps(["a list"]), json.dumps({SESSION_START.SESSION_ID_KEY: "../escape"}), json.dumps({})):
            self.assertEqual(self.run_main(event_text, environ), 0)
        self.assertFalse(self.env_file.exists())
        self.assertFalse(self.sessions.exists())

    def test_without_a_file_of_exports_the_folder_is_still_made_and_an_existing_one_is_kept(self) -> None:
        kept = make_session_folder(self.sessions, SESSION_ID) / "kept.txt"
        kept.write_text("kept", encoding="utf-8")
        self.assertEqual(self.run_main(json.dumps({SESSION_START.SESSION_ID_KEY: SESSION_ID}), {}), 0)
        self.assertEqual(kept.read_text(encoding="utf-8"), "kept")
        self.assertFalse(self.env_file.exists())

    def test_a_file_of_exports_that_cannot_be_written_still_exits_zero(self) -> None:
        environ = {SESSION_START.ENV_FILE_VARIABLE: str(self.root / "missing" / "env.sh")}
        self.assertEqual(self.run_main(json.dumps({SESSION_START.SESSION_ID_KEY: SESSION_ID}), environ), 0)
        self.assertIsNotNone(find_session_folder(self.sessions, SESSION_ID))

    def test_the_origin_keeps_the_folder_of_the_first_start_and_the_latest_transcript(self) -> None:
        started_in = "/srv/bakery"
        starts = ((started_in, "/srv/logs/one.jsonl", "/srv/logs/one.jsonl"), ("/srv/bakery/shop", "/srv/logs/two.jsonl", "/srv/logs/two.jsonl"), ("", "", "/srv/logs/two.jsonl"))
        for folder, transcript, kept_transcript in starts:
            event = {SESSION_START.SESSION_ID_KEY: SESSION_ID, SESSION_START.CWD_KEY: folder, SESSION_START.TRANSCRIPT_PATH_KEY: transcript}
            self.assertEqual(self.run_main(json.dumps(event), {}), 0)
            origin = SESSION_ORIGIN.read_origin(find_session_folder(self.sessions, SESSION_ID))
            self.assertEqual(origin, (started_in, kept_transcript))

    def test_a_text_over_the_output_limit_ends_with_a_notice_inside_it_even_when_the_report_cannot_be_imported(self) -> None:
        output = io.StringIO()
        long_fault = ImportError("x" * SESSION_START.OUTPUT_LIMIT)
        with mock.patch.object(SESSION_START, "report_for", side_effect=long_fault), contextlib.redirect_stdout(output):
            SESSION_START.print_report({}, {})
        printed = output.getvalue().removesuffix("\n")
        self.assertTrue(printed.endswith(SESSION_START.CUT_NOTICE))
        self.assertEqual(len(printed), SESSION_START.OUTPUT_LIMIT)
        self.assertEqual(SESSION_START.within_output_limit("short"), "short")

    # The Wiring Run //

    def hooks_of_a_wiring(self, root: Path, options: dict) -> Tuple[list, str, str, List[str]]:
        """Wire the module with the options given, and give the hooks at a session's start that run its script, the engine's root, the wired folder, and the issues' messages."""
        root.mkdir(exist_ok=True)
        modules = [LoadedModule(MODULE_FOLDER, options=options), LoadedModule(agent_module_folder(BRAND))]
        wiring = wire_temporary_profile(root, BRAND, modules, profile_name="bakery")
        wired = wiring.result.wired_folder
        settings = json.loads((wired / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))
        entries = [entry for entry in settings.get("hooks", {}).get(SESSION_START_HOOK.SESSION_START_EVENT, []) if SESSION_START_HOOK.SESSION_START_SCRIPT in entry["hooks"][0]["command"]]
        return entries, str(wiring.engine), str(wired), [issue["message"] for issue in wiring.result.issues.as_dicts()]

    def test_each_mix_of_the_switches_hands_one_hook_for_the_features_that_are_on_or_none(self) -> None:
        for number, switched in enumerate(itertools.product((True, False), repeat=len(SESSION_START_HOOK.FEATURES_IN_ORDER))):
            switches = dict(zip(SESSION_START_HOOK.FEATURES_IN_ORDER, switched))
            features = [feature for feature, on in switches.items() if on]
            days = DEFAULT_UNUSED_DAYS if SESSION_START_HOOK.CLEANUP_FEATURE in features else None
            with self.subTest(switches=switches):
                entries, engine, wired, issues = self.hooks_of_a_wiring(self.root / f"mix-{number}", {FEATURES_KEY: switches})
                self.assertEqual(issues, [])
                expected = [SESSION_START_HOOK.session_start_hook(engine, wired, str(MODULE_FOLDER), features, days)] if features else []
                self.assertEqual(entries, expected)


if __name__ == "__main__":
    unittest.main()
