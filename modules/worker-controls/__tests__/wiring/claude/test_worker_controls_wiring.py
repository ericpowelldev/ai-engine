"""Tests of wiring a temporary profile that loads worker-controls, a fixture module that hands parts for a worker, and the agent module of the brand Claude, on a temporary engine root and a temporary home: the workers' definition files, the parts each tier carries, the model and effort of each tier, the guidance in the always-on text, the handed hooks in the settings file, the settings file of the limits, the issues of each wiring, and the hooks run through the entry script on a fixture transcript."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, module_source, wire_temporary_profile
from baseline.connectors.wire_profile import WireProfileResult
from baseline.connectors.wiring_load import PHASE_READ, PHASE_WRITE, load_wiring
from baseline.issues.issues import Issues
from lib.forms.worker_tiers import WORKER_TIERS
from lib.names.names import path_key
from lib.runs.runs import run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[3]
WIRING_FOLDER = MODULE_FOLDER / "wiring" / "claude"
DEFAULT_OPTIONS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]
# The module key that the engine keys this module by.
MODULE_KEY = path_key(MODULE_FOLDER)
BRAND = WIRING_FOLDER.name
FIXTURE_MODULE = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude" / "packing-list"
SESSION_TRANSCRIPT = MODULE_FOLDER / "__fixtures__" / "wiring" / "claude" / "sess1.jsonl"
SESSION_ID = "sess1"
WORKER_ID = "a1"
INSTRUCTION_FILE = "CLAUDE.md"
AGENTS_FOLDER = "agents"
SETTINGS_FILE_NAME = "settings.json"
TIMEOUT_SECONDS = 30
NOTES_TEXT = "Pack the tent poles last."
TERMS_TEXT = "- fly: the outer sheet of a tent."
SMALLEST, LARGEST = WORKER_TIERS[0], WORKER_TIERS[-1]
MIDDLE = WORKER_TIERS[len(WORKER_TIERS) // 2]

# HELPERS ---------------------------------------------------------------- #


def wiring_files():
    """Load this module's wiring for the brand and give its files of definitions, of tier models, of guidance, and of the hooks."""
    wirings = load_wiring([SimpleNamespace(key=MODULE_KEY, folder=str(MODULE_FOLDER))], BRAND, Issues())
    definitions = importlib.import_module(wirings[0].connectors[PHASE_WRITE][0].function.__module__)
    package = definitions.__name__.rsplit(".", 2)[0]
    read_connectors = [connector for connector in wirings[0].connectors[PHASE_READ] if connector.folder == BRAND]
    hooks = importlib.import_module(read_connectors[0].function.__module__)
    return definitions, importlib.import_module(f"{package}.{BRAND}.tier_models"), importlib.import_module(f"{package}.shared.tier_guidance"), hooks


def front_value(text: str, key: str) -> Optional[str]:
    """Read one line of a definition's frontmatter, or None when it has none."""
    head = text.split("---")[1]
    for line in head.splitlines():
        if line.startswith(f"{key}: "):
            return line[len(key) + 2:]
    return None


def commands_of(settings: dict, event: str) -> List[str]:
    """Give every command that the settings file's hooks run on an event."""
    return [hook["command"] for group in settings.get("hooks", {}).get(event, []) for hook in group["hooks"]]


def group_of_command(settings: dict, event: str, command: str) -> Optional[dict]:
    """Give the group of an event whose hook runs a command, or None."""
    for group in settings.get("hooks", {}).get(event, []):
        if any(hook["command"] == command for hook in group["hooks"]):
            return group
    return None


# VARIABLES ---------------------------------------------------------------- #

DEFINITIONS, TIER_MODELS, TIER_GUIDANCE, LIMIT_HOOKS = wiring_files()
LIMIT_SETTINGS = LIMIT_HOOKS.LIMIT_SETTINGS
WORKER_FILES = {tier: DEFINITIONS.WORKER_FILE.format(tier=tier) for tier in WORKER_TIERS}

# CORE - TESTS ---------------------------------------------------------------- #


class WorkerControlsWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, options: dict, fixture_options: Optional[dict] = None, with_agent_module: bool = True) -> WireProfileResult:
        """Wire a profile that loads the fixture module, this module with the given options, and the agent module unless told not to, which installs no plugin."""
        modules = [LoadedModule(FIXTURE_MODULE, options=fixture_options or {}), LoadedModule(MODULE_FOLDER, options=options)]
        if with_agent_module:
            modules.append(LoadedModule(agent_module_folder(BRAND)))
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="camping")
        self.home, self.engine = wiring.home, wiring.engine
        return wiring.result

    def definitions(self, result: WireProfileResult) -> Dict[str, str]:
        """Read every written definition file by its path in the wired folder."""
        folder = result.wired_folder / AGENTS_FOLDER
        return {path.relative_to(result.wired_folder).as_posix(): path.read_text(encoding="utf-8") for path in folder.glob("*.md")} if folder.is_dir() else {}

    def command(self, result: WireProfileResult, script: str) -> str:
        """Give the command that a hook of a script of this module runs."""
        return run_line(str(self.engine), result.wired_folder, MODULE_FOLDER, script)

    def written_settings(self, result: WireProfileResult) -> dict:
        """Read the agent's settings file of the wired folder."""
        return json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))

    def run_hook(self, result: WireProfileResult, command: str, event: dict) -> subprocess.CompletedProcess:
        """Run a hook's command through the entry script of the temporary engine root, in a session with no session variable."""
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(["bash", "-c", command], input=json.dumps(event), capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)

    # The Definitions //

    def test_each_tier_and_the_explorer_get_a_definition_with_the_tiers_model_and_no_issues(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        files = self.definitions(result)
        self.assertEqual(set(files), set(WORKER_FILES.values()) | {DEFINITIONS.EXPLORER_FILE})
        for tier in WORKER_TIERS:
            text = files[WORKER_FILES[tier]]
            self.assertEqual(front_value(text, "name"), DEFINITIONS.WORKER_NAME.format(tier=tier))
            self.assertEqual(front_value(text, "model"), TIER_MODELS.DEFAULT_TIER_MODELS[tier]["model"])
            self.assertEqual(front_value(text, "effort"), TIER_MODELS.DEFAULT_TIER_MODELS[tier]["effort"] or None)
        explorer = files[DEFINITIONS.EXPLORER_FILE]
        self.assertEqual(front_value(explorer, "name"), DEFINITIONS.EXPLORER_NAME)
        self.assertEqual(front_value(explorer, "model"), TIER_MODELS.DEFAULT_TIER_MODELS[TIER_GUIDANCE.EXPLORER_TIER]["model"])

    def test_a_worker_definition_lists_no_disallowed_tool_and_the_explorer_lists_the_tools_that_write(self) -> None:
        files = self.definitions(self.wire({}))
        for tier in WORKER_TIERS:
            self.assertIsNone(front_value(files[WORKER_FILES[tier]], "disallowedTools"))
        self.assertEqual(set(front_value(files[DEFINITIONS.EXPLORER_FILE], "disallowedTools").split(", ")), set(DEFINITIONS.EXPLORER_DISALLOWED_TOOLS))

    def test_each_tier_carries_the_parts_of_its_content_types_in_the_order_handed(self) -> None:
        result = self.wire({"tier_content_types": {SMALLEST: ["notes"], LARGEST: ["terms", "notes"]}})
        self.assertEqual(result.issues.as_dicts(), [])
        files = self.definitions(result)
        smallest, largest, middle = files[WORKER_FILES[SMALLEST]], files[WORKER_FILES[LARGEST]], files[WORKER_FILES[MIDDLE]]
        self.assertTrue(NOTES_TEXT in smallest and TERMS_TEXT not in smallest)
        self.assertLess(largest.index(NOTES_TEXT), largest.index(TERMS_TEXT))
        self.assertTrue(NOTES_TEXT not in middle and TERMS_TEXT not in middle)
        self.assertIn(NOTES_TEXT, files[DEFINITIONS.EXPLORER_FILE])

    def test_a_malformed_part_is_an_issue_and_the_others_are_carried(self) -> None:
        result = self.wire({"tier_content_types": {LARGEST: ["notes", "terms"]}}, {"hand_malformed_part": True})
        self.assertEqual(len(result.issues.as_dicts()), 1)
        largest = self.definitions(result)[WORKER_FILES[LARGEST]]
        self.assertTrue(NOTES_TEXT in largest and TERMS_TEXT in largest)

    def test_an_option_tier_content_types_that_is_no_object_is_one_issue_and_every_worker_carries_no_part(self) -> None:
        for option in ([], "notes"):
            with self.subTest(option=option):
                result = self.wire({"tier_content_types": option})
                self.assertEqual(len(result.issues.as_dicts()), 1)
                files = self.definitions(result)
                self.assertEqual(set(files), set(WORKER_FILES.values()) | {DEFINITIONS.EXPLORER_FILE})
                for text in files.values():
                    self.assertTrue(NOTES_TEXT not in text and TERMS_TEXT not in text)

    def test_a_tier_whose_entry_is_no_list_of_names_gets_no_worker_and_the_others_are_written(self) -> None:
        for entry in ("notes", ["Notes"], [3]):
            with self.subTest(entry=entry):
                result = self.wire({"tier_content_types": {MIDDLE: entry, LARGEST: ["notes"]}})
                files = self.definitions(result)
                self.assertNotIn(WORKER_FILES[MIDDLE], files)
                self.assertEqual(len(files), len(WORKER_TIERS))
                self.assertIn(NOTES_TEXT, files[WORKER_FILES[LARGEST]])
                issues = result.issues.as_dicts()
                self.assertEqual(len(issues), 1)
                self.assertIn(MIDDLE, issues[0]["message"])

    def test_an_unusable_smallest_tier_entry_of_tier_content_types_leaves_out_the_explorer_too(self) -> None:
        files = self.definitions(self.wire({"tier_content_types": {SMALLEST: "notes"}}))
        self.assertFalse({WORKER_FILES[SMALLEST], DEFINITIONS.EXPLORER_FILE} & set(files))
        self.assertIn(WORKER_FILES[LARGEST], files)

    def test_a_key_of_tier_content_types_that_is_no_tier_is_one_issue_and_every_worker_is_written(self) -> None:
        result = self.wire({"tier_content_types": {"huge": ["notes"], LARGEST: ["notes"]}})
        files = self.definitions(result)
        self.assertEqual(len(files), len(WORKER_TIERS) + 1)
        self.assertIn(NOTES_TEXT, files[WORKER_FILES[LARGEST]])
        issues = result.issues.as_dicts()
        self.assertEqual(len(issues), 1)
        self.assertIn("huge", issues[0]["message"])

    # The Brand's Group Of Tiers //

    def test_the_brands_group_lays_over_the_defaults_and_another_brands_group_is_ignored(self) -> None:
        brand_tiers = {BRAND: {MIDDLE: {"model": "chosen-model"}, LARGEST: {"effort": ""}}, "other": {SMALLEST: {"model": "ignored"}}}
        result = self.wire({"brand_tiers": brand_tiers})
        self.assertEqual(result.issues.as_dicts(), [])
        files = self.definitions(result)
        self.assertEqual(front_value(files[WORKER_FILES[MIDDLE]], "model"), "chosen-model")
        self.assertEqual(front_value(files[WORKER_FILES[MIDDLE]], "effort"), TIER_MODELS.DEFAULT_TIER_MODELS[MIDDLE]["effort"] or None)
        self.assertIsNone(front_value(files[WORKER_FILES[LARGEST]], "effort"))
        self.assertEqual(front_value(files[WORKER_FILES[SMALLEST]], "model"), TIER_MODELS.DEFAULT_TIER_MODELS[SMALLEST]["model"])

    def test_a_tier_with_an_unusable_entry_gets_no_worker_and_one_issue(self) -> None:
        result = self.wire({"brand_tiers": {BRAND: {MIDDLE: {"effort": "extreme"}}}})
        files = self.definitions(result)
        self.assertNotIn(WORKER_FILES[MIDDLE], files)
        self.assertEqual(len(files), len(WORKER_TIERS))
        issues = result.issues.as_dicts()
        self.assertEqual(len(issues), 1)
        self.assertIn(MIDDLE, issues[0]["message"])

    def test_an_unusable_smallest_tier_leaves_out_the_explorer_too(self) -> None:
        files = self.definitions(self.wire({"brand_tiers": {BRAND: {SMALLEST: {"model": ""}}}}))
        self.assertFalse({WORKER_FILES[SMALLEST], DEFINITIONS.EXPLORER_FILE} & set(files))

    def test_a_brand_group_that_is_no_object_keyed_by_tiers_takes_its_default_with_one_issue(self) -> None:
        for option in ({BRAND: {"huge": {"model": "x"}}}, {BRAND: []}, []):
            with self.subTest(option=option):
                result = self.wire({"brand_tiers": option})
                files = self.definitions(result)
                self.assertEqual(len(files), len(WORKER_TIERS) + 1)
                for tier in WORKER_TIERS:
                    self.assertEqual(front_value(files[WORKER_FILES[tier]], "model"), TIER_MODELS.DEFAULT_TIER_MODELS[tier]["model"])
                self.assertEqual(len(result.issues.as_dicts()), 1)

    # The Guidance //

    def test_the_guidance_reaches_the_always_on_text_with_each_tier(self) -> None:
        text = (self.wire({}).wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8")
        self.assertIn(TIER_GUIDANCE.GUIDANCE_HEADING, text)
        for tier in WORKER_TIERS:
            self.assertIn(f"- `{tier}`: {TIER_GUIDANCE.TIER_PURPOSES[tier]}.", text)

    def test_a_place_that_is_no_whole_number_takes_its_default_with_an_issue(self) -> None:
        result = self.wire({"place": "first"})
        self.assertIn(TIER_GUIDANCE.GUIDANCE_HEADING, (result.wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8"))
        self.assertEqual(len(result.issues.as_dicts()), 1)

    # The Limits Wiring //

    def test_the_hooks_and_the_settings_file_are_written_with_only_the_listed_issue(self) -> None:
        result = self.wire({})
        self.assertEqual(result.issues.as_dicts(), [])
        settings = self.written_settings(result)
        guard = group_of_command(settings, LIMIT_HOOKS.BEFORE_TOOL_EVENT, self.command(result, LIMIT_HOOKS.GUARD_SCRIPT))
        self.assertEqual(guard["matcher"], LIMIT_HOOKS.LAUNCH_MATCHER)
        turn = group_of_command(settings, LIMIT_HOOKS.BEFORE_TOOL_EVENT, self.command(result, LIMIT_HOOKS.TURN_LIMIT_SCRIPT))
        self.assertNotIn("matcher", turn)
        for event in LIMIT_HOOKS.AFTER_TOOL_EVENTS:
            self.assertIn(self.command(result, LIMIT_HOOKS.TOKEN_LIMIT_SCRIPT), commands_of(settings, event))
        limits = LIMIT_SETTINGS.read_limit_settings(result.wired_folder, MODULE_KEY)
        self.assertTrue(Path(limits[LIMIT_SETTINGS.TRANSCRIPT_READER_KEY]).is_file())

    def test_a_guard_turned_off_and_no_turn_limit_leave_only_the_soft_token_limit(self) -> None:
        result = self.wire({"guard": False, "turn_limit": 0})
        self.assertEqual(result.issues.as_dicts(), [])
        settings = self.written_settings(result)
        ours = [command for command in commands_of(settings, LIMIT_HOOKS.BEFORE_TOOL_EVENT) if str(MODULE_FOLDER) in command]
        self.assertEqual(ours, [])
        self.assertIn(self.command(result, LIMIT_HOOKS.TOKEN_LIMIT_SCRIPT), commands_of(settings, LIMIT_HOOKS.AFTER_TOOL_EVENTS[0]))

    def test_an_unusable_limit_option_takes_its_default_with_one_issue(self) -> None:
        result = self.wire({"tier_limits": {"huge": {"turn_limit": 3}}})
        self.assertEqual(len(result.issues.as_dicts()), 1)
        limits = LIMIT_SETTINGS.read_limit_settings(result.wired_folder, MODULE_KEY)
        self.assertEqual(limits[LIMIT_SETTINGS.TIER_LIMITS_OPTION], LIMIT_SETTINGS.limits_by_tier(DEFAULT_OPTIONS))
        settings = self.written_settings(result)
        self.assertIn(self.command(result, LIMIT_HOOKS.TOKEN_LIMIT_SCRIPT), commands_of(settings, LIMIT_HOOKS.AFTER_TOOL_EVENTS[0]))

    def test_without_a_transcript_reader_only_the_guard_is_handed(self) -> None:
        result = self.wire({}, with_agent_module=False)
        sources = [issue["source"] for issue in result.issues.as_dicts()]
        self.assertEqual(sources, [module_source(MODULE_FOLDER)])
        self.assertFalse((result.wired_folder / LIMIT_SETTINGS.settings_path(MODULE_KEY)).exists())

    # The Hooks Through The Entry Script //

    def test_the_hooks_block_a_worker_and_note_a_step_once_on_a_fixture_transcript(self) -> None:
        result = self.wire({"soft_token_limit": 300, "soft_token_step": 1000, "turn_limit": 2})
        worker_event = {"session_id": SESSION_ID, "agent_id": WORKER_ID, "agent_type": "worker-md", "transcript_path": str(SESSION_TRANSCRIPT)}
        guard = self.command(result, LIMIT_HOOKS.GUARD_SCRIPT)
        blocked = self.run_hook(result, guard, worker_event)
        self.assertEqual(blocked.returncode, 2)
        self.assertTrue(blocked.stderr.strip())
        main_event = {key: value for key, value in worker_event.items() if key not in ("agent_id", "agent_type")}
        self.assertEqual(self.run_hook(result, guard, main_event).returncode, 0)
        turn = self.run_hook(result, self.command(result, LIMIT_HOOKS.TURN_LIMIT_SCRIPT), worker_event)
        self.assertEqual(turn.returncode, 2)
        token_command = self.command(result, LIMIT_HOOKS.TOKEN_LIMIT_SCRIPT)
        after_event = dict(worker_event, hook_event_name=LIMIT_HOOKS.AFTER_TOOL_EVENTS[0])
        noted = self.run_hook(result, token_command, after_event)
        self.assertEqual((noted.returncode, noted.stderr), (0, ""))
        output = json.loads(noted.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], LIMIT_HOOKS.AFTER_TOOL_EVENTS[0])
        self.assertIn("305", output["additionalContext"])
        self.assertEqual(self.run_hook(result, token_command, after_event).stdout, "")


class TierNamesTest(unittest.TestCase):
    def test_the_purposes_and_the_default_models_each_name_every_tier_and_only_the_tiers(self) -> None:
        self.assertEqual(set(TIER_GUIDANCE.TIER_PURPOSES), set(WORKER_TIERS))
        self.assertEqual(set(TIER_MODELS.DEFAULT_TIER_MODELS), set(WORKER_TIERS))

    def test_the_defaults_give_each_tier_a_usable_entry(self) -> None:
        for entry in TIER_MODELS.DEFAULT_TIER_MODELS.values():
            self.assertIsNone(TIER_MODELS.tier_entry_problem(entry))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
