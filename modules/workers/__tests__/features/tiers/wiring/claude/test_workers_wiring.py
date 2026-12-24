"""Tests of wiring a temporary profile that loads workers, a fixture module that hands parts for a worker, and the agent module of the brand Claude, on a temporary engine root and a temporary home: the workers' definition files, the parts each tier carries, the model and effort of each tier, the guidance in the always-on text, what each definition leaves out of a worker, the handed hooks in the settings file, the settings file of the limits, the load that each definition states, the issues of each wiring, and the hooks run through the entry script on a fixture transcript."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional

from baseline.__tests__.engine_test_helpers import LoadedModule, agent_module_folder, module_source, stock_limits, wire_temporary_profile, wiring_file
from baseline.features.issues.issues import Issues
from baseline.features.modules.module_code import import_module_file
from baseline.features.wired_folder.places import places_of, read_places
from baseline.features.wired_folder.writer import PART_ALWAYS_ON, Writer
from baseline.features.wiring.session_context import Amender, Handoffs, ModuleFacts, ProfileFacts, SessionEnvs, SessionFacts, context_for
from baseline.features.wiring.wire_profile import WireProfileResult
from baseline.features.wiring.wiring_load import PHASE_WRITE
from lib.forms.worker_part import WORKER_PART
from lib.forms.worker_tiers import WORKER_TIERS
from lib.names.names import path_key
from lib.runs.runs import event_run_line

# CONSTANTS ---------------------------------------------------------------- #

MODULE_FOLDER = Path(__file__).resolve().parents[5]
DEFAULT_OPTIONS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]
# The group that each option of the module sits in.
OPTION_GROUPS = {name: group for group, options in DEFAULT_OPTIONS.items() for name in options}
# The module key that the engine keys this module by.
MODULE_KEY = path_key(MODULE_FOLDER)
BRAND = Path(__file__).resolve().parent.name
FIXTURES = MODULE_FOLDER / "__fixtures__" / "features" / "tiers" / "wiring" / BRAND
FIXTURE_MODULE = FIXTURES / "packing-list"
SESSION_TRANSCRIPT = FIXTURES / "sess1.jsonl"
SESSION_ID = "sess1"
WORKER_ID = "a1"
INSTRUCTION_FILE = "CLAUDE.md"
AGENTS_FOLDER = "agents"
SETTINGS_FILE_NAME = "settings.json"
TIMEOUT_SECONDS = 30
NOTES_TEXT = "Pack the tent poles last."
TERMS_TEXT = "- fly: the outer sheet of a tent."
# The piece of the always-on text that the fixture module hands, and its place.
WEATHER_TEXT = "Check the weather before you pack."
WEATHER_PLACE = 50
SMALLEST, LARGEST = WORKER_TIERS[0], WORKER_TIERS[-1]
MIDDLE = WORKER_TIERS[len(WORKER_TIERS) // 2]

# VARIABLES ---------------------------------------------------------------- #

DEFINITIONS = wiring_file(MODULE_FOLDER, "tiers", BRAND, "worker_definitions")
WORKER_LEADS = wiring_file(MODULE_FOLDER, "tiers", "shared", "worker_leads")
TIER_MODELS = wiring_file(MODULE_FOLDER, "tiers", BRAND, "tier_models")
TIER_GUIDANCE = wiring_file(MODULE_FOLDER, "tiers", "shared", "tier_guidance")
LIMIT_HOOKS = wiring_file(MODULE_FOLDER, "limits", BRAND, "limit_hooks")
LIMIT_RULES = import_module_file(MODULE_FOLDER / "features" / "limits" / "limit_rules.py")
LIMIT_SETTINGS = import_module_file(MODULE_FOLDER / "features" / "limits" / "limit_settings.py")
WORKER_FILES = {tier: DEFINITIONS.WORKER_FILE.format(tier=tier) for tier in WORKER_TIERS}

# HELPERS ---------------------------------------------------------------- #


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


def every_tier(**limits: int) -> dict:
    """Give the profile's limits of the workers that state the same limits for every tier, since a profile's limits merge over the engine's own tier by tier."""
    return {"workers": {"tiers": {tier: dict(limits) for tier in WORKER_TIERS}}}


# CORE - TESTS ---------------------------------------------------------------- #


class WorkersWiringTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(os.path.realpath(temporary.name))

    def wire(self, options: dict, fixture_options: Optional[dict] = None, with_agent_module: bool = True, limits: Optional[dict] = None, features: Optional[dict] = None) -> WireProfileResult:
        """Wire a profile that loads the fixture module, this module with the given options and switches of its features, and the agent module unless told not to, which installs no plugin."""
        grouped: dict = {}
        for name, value in options.items():
            grouped.setdefault(OPTION_GROUPS[name], {})[name] = value
        if features:
            grouped["features"] = features
        modules = [LoadedModule(FIXTURE_MODULE, options=fixture_options or {}), LoadedModule(MODULE_FOLDER, options=grouped)]
        if with_agent_module:
            modules.append(LoadedModule(agent_module_folder(BRAND)))
        wiring = wire_temporary_profile(self.root, BRAND, modules, profile_name="camping", limits=limits)
        self.home, self.engine = wiring.home, wiring.engine
        return wiring.result

    def definitions(self, result: WireProfileResult) -> Dict[str, str]:
        """Read every written definition file by its path in the wired folder."""
        folder = result.wired_folder / AGENTS_FOLDER
        return {path.relative_to(result.wired_folder).as_posix(): path.read_text(encoding="utf-8") for path in folder.glob("*.md")} if folder.is_dir() else {}

    def command(self, result: WireProfileResult, script: str) -> str:
        """Give the command that a hook of a script of this module runs."""
        return event_run_line(str(self.engine), result.wired_folder, MODULE_FOLDER, script)

    def written_settings(self, result: WireProfileResult) -> dict:
        """Read the agent's settings file of the wired folder."""
        return json.loads((result.wired_folder / SETTINGS_FILE_NAME).read_text(encoding="utf-8"))

    def run_hook(self, result: WireProfileResult, command: str, event: dict) -> subprocess.CompletedProcess:
        """Run a hook's command through the entry script of the temporary engine root, in a session with no session variable."""
        environment = {"HOME": str(self.home), "PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(["bash", "-c", command], input=json.dumps(event), capture_output=True, text=True, env=environment, timeout=TIMEOUT_SECONDS)

    def assert_denied(self, done: subprocess.CompletedProcess, reason: str) -> None:
        """Check that a hook's command denied the call with a reason that holds the text."""
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        answer = json.loads(done.stdout)["hookSpecificOutput"]
        self.assertEqual((answer["hookEventName"], answer["permissionDecision"]), (LIMIT_HOOKS.BEFORE_TOOL_EVENT, "deny"))
        self.assertIn(reason, answer["permissionDecisionReason"])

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
            for part in (f" {tier} tier", TIER_GUIDANCE.TIER_PURPOSES[tier]):
                self.assertIn(part, front_value(text, "description"))
        explorer = files[DEFINITIONS.EXPLORER_FILE]
        self.assertEqual(front_value(explorer, "name"), DEFINITIONS.EXPLORER_NAME)
        self.assertEqual(front_value(explorer, "model"), TIER_MODELS.DEFAULT_TIER_MODELS[TIER_GUIDANCE.EXPLORER_TIER]["model"])

    def assert_disallowed(self, files: Dict[str, str], tools: set) -> None:
        """Check the tools that each tier's worker may not use, and that the explorer may use none that writes either."""
        for tier in WORKER_TIERS:
            self.assertEqual(set(front_value(files[WORKER_FILES[tier]], "disallowedTools").split(", ")), tools)
        self.assertEqual(set(front_value(files[DEFINITIONS.EXPLORER_FILE], "disallowedTools").split(", ")), tools | set(DEFINITIONS.EXPLORER_DISALLOWED_TOOLS))

    def test_with_the_guard_no_definition_leaves_a_tool_that_a_worker_can_never_use(self) -> None:
        self.assert_disallowed(self.definitions(self.wire({})), {LIMIT_HOOKS.LAUNCH_TOOL, DEFINITIONS.FINDINGS_TOOL})

    def test_without_the_guard_or_its_feature_a_worker_keeps_the_tool_that_starts_a_worker(self) -> None:
        for options, features in (({"guard": False}, None), ({}, {"limits": False})):
            with self.subTest(options=options, features=features):
                self.assert_disallowed(self.definitions(self.wire(options, features=features)), {DEFINITIONS.FINDINGS_TOOL})

    def test_each_definition_leaves_out_the_main_agents_always_on_text(self) -> None:
        files = self.definitions(self.wire({}))
        self.assertTrue(files)
        for path, text in files.items():
            with self.subTest(path=path):
                self.assertEqual(front_value(text, "omitClaudeMd"), "true")
                self.assertNotIn(WEATHER_TEXT, text)

    def test_a_definition_opens_with_its_lead_and_states_the_size_of_a_report_only_above_zero(self) -> None:
        for limit in (1234, 0):
            with self.subTest(limit=limit):
                files = self.definitions(self.wire({}, limits={"workers": {"report": limit}}))
                leads = {WORKER_FILES[MIDDLE]: WORKER_LEADS.worker_lead(limit), DEFINITIONS.EXPLORER_FILE: WORKER_LEADS.explorer_lead(limit)}
                for path, lead in leads.items():
                    self.assertTrue(files[path].split("---\n", 2)[2].strip().startswith(lead))
                    self.assertEqual("characters" in lead, limit > 0)
                    self.assertEqual(str(limit) in lead, limit > 0)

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

    def test_the_guidance_reaches_the_always_on_text_and_the_explorer_names_its_tier(self) -> None:
        result = self.wire({})
        text = (result.wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8")
        self.assertIn(f"{TIER_GUIDANCE.GUIDANCE_HEADING}\n\n{TIER_GUIDANCE.GUIDANCE_TEXT}\n\n{TIER_GUIDANCE.brief_text(stock_limits()['workers']['brief'])}", text)
        description = front_value(self.definitions(result)[DEFINITIONS.EXPLORER_FILE], "description")
        self.assertIn(f"the {TIER_GUIDANCE.EXPLORER_TIER} tier", description)

    def test_the_guidance_names_each_part_of_a_brief_and_its_size_only_above_zero(self) -> None:
        for limit in (1234, 0):
            with self.subTest(limit=limit):
                text = (self.wire({}, limits={"workers": {"brief": limit}}).wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8")
                self.assertIn(", ".join(LIMIT_RULES.BRIEF_PARTS), text)
                self.assertEqual(TIER_GUIDANCE.BRIEF_SIZE_TEXT.format(limit=limit) in text, limit > 0)

    def test_a_brand_whose_wiring_defines_no_workers_is_handed_no_guidance(self) -> None:
        handed = []
        context = SimpleNamespace(brand="other-brand", module_folder=str(MODULE_FOLDER), handoffs=SimpleNamespace(hand=lambda name, value: handed.append(name)))
        TIER_GUIDANCE.hand_tier_guidance(context)
        self.assertEqual(handed, [])

    def test_the_guidance_stands_at_the_place_that_is_set(self) -> None:
        for place, comes_first in ((WEATHER_PLACE - 1, True), (WEATHER_PLACE + 1, False)):
            with self.subTest(place=place):
                text = (self.wire({"place": place}).wired_folder / INSTRUCTION_FILE).read_text(encoding="utf-8")
                self.assertEqual(text.index(TIER_GUIDANCE.GUIDANCE_HEADING) < text.index(WEATHER_TEXT), comes_first)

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
        brief = group_of_command(settings, LIMIT_HOOKS.TOOL_RAN_EVENT, self.command(result, LIMIT_HOOKS.BRIEF_SCRIPT))
        self.assertEqual(brief["matcher"], LIMIT_HOOKS.LAUNCH_MATCHER)
        for event in (LIMIT_HOOKS.BEFORE_TOOL_EVENT, *LIMIT_HOOKS.AFTER_TOOL_EVENTS):
            self.assertNotIn("matcher", group_of_command(settings, event, self.command(result, LIMIT_HOOKS.LIMITS_SCRIPT)))
        limits = LIMIT_SETTINGS.read_limit_settings(result.wired_folder, MODULE_KEY)
        self.assertTrue(Path(limits[LIMIT_SETTINGS.TRANSCRIPT_READER_KEY]).is_file())

    def test_a_guard_turned_off_and_no_turn_limit_leave_no_hook_before_a_call(self) -> None:
        result = self.wire({"guard": False}, limits=every_tier(turns=0))
        self.assertEqual(result.issues.as_dicts(), [])
        settings = self.written_settings(result)
        self.assertEqual([command for command in commands_of(settings, LIMIT_HOOKS.BEFORE_TOOL_EVENT) if str(MODULE_FOLDER) in command], [])
        for event in LIMIT_HOOKS.AFTER_TOOL_EVENTS:
            self.assertIn(self.command(result, LIMIT_HOOKS.LIMITS_SCRIPT), commands_of(settings, event))

    def test_the_check_of_a_brief_has_no_hook_while_its_option_or_its_feature_is_off(self) -> None:
        for options, features in (({LIMIT_SETTINGS.BRIEF_OPTION: False}, None), ({}, {"limits": False})):
            with self.subTest(options=options, features=features):
                result = self.wire(options, features=features)
                self.assertEqual(result.issues.as_dicts(), [])
                self.assertNotIn(self.command(result, LIMIT_HOOKS.BRIEF_SCRIPT), commands_of(self.written_settings(result), LIMIT_HOOKS.TOOL_RAN_EVENT))

    def test_an_unusable_limit_takes_the_engines_own_value_with_one_issue(self) -> None:
        result = self.wire({}, limits={"workers": {"tiers": {MIDDLE: {"token_step": 0}}}})
        self.assertEqual(len(result.issues.as_dicts()), 1)
        limits = LIMIT_SETTINGS.read_limit_settings(result.wired_folder, MODULE_KEY)
        self.assertEqual(limits[LIMIT_SETTINGS.TIERS], stock_limits()["workers"]["tiers"])
        settings = self.written_settings(result)
        self.assertIn(self.command(result, LIMIT_HOOKS.LIMITS_SCRIPT), commands_of(settings, LIMIT_HOOKS.BEFORE_TOOL_EVENT))

    def test_without_a_transcript_reader_the_settings_file_is_written_only_for_the_check_of_a_brief(self) -> None:
        for brief in (True, False):
            with self.subTest(brief=brief):
                result = self.wire({LIMIT_SETTINGS.BRIEF_OPTION: brief}, with_agent_module=False)
                sources = [issue["source"] for issue in result.issues.as_dicts()]
                self.assertEqual(set(sources), {module_source(MODULE_FOLDER)})
                path = result.wired_folder / read_places(result.wired_folder).wired_module_file(MODULE_KEY, LIMIT_SETTINGS.SETTINGS_FILE_NAME)
                self.assertEqual(path.exists(), brief)
                self.assertEqual(LIMIT_SETTINGS.read_brief_limit(result.wired_folder, MODULE_KEY), stock_limits()["workers"]["brief"] if brief else None)

    def test_without_a_transcript_reader_only_the_guard_and_the_check_of_a_brief_have_a_hook(self) -> None:
        context = SimpleNamespace(places=SimpleNamespace(engine_root="/srv/engine"), module_folder=str(MODULE_FOLDER), writer=SimpleNamespace(wired_folder=Path("/srv/wired")))
        options = {LIMIT_SETTINGS.BRIEF_OPTION: True, LIMIT_SETTINGS.GUARD_OPTION: True}
        hooks = LIMIT_HOOKS.limit_hooks(context, options, stock_limits()["workers"]["tiers"], with_reader=False)
        self.assertEqual({event: [group["matcher"] for group in groups] for event, groups in hooks.items()}, {event: [LIMIT_HOOKS.LAUNCH_MATCHER] for event in (LIMIT_HOOKS.BEFORE_TOOL_EVENT, LIMIT_HOOKS.TOOL_RAN_EVENT)})

    # The Hooks Through The Entry Script //

    def test_the_hooks_block_a_worker_and_note_a_step_once_on_a_fixture_transcript(self) -> None:
        limits_stated = every_tier(soft_tokens=300, token_step=1000, turns=0)
        limits_stated["workers"]["tiers"][MIDDLE]["turns"] = 2
        result = self.wire({}, limits=limits_stated)
        worker_event = {"session_id": SESSION_ID, "agent_id": WORKER_ID, "agent_type": f"worker-{MIDDLE}", "transcript_path": str(SESSION_TRANSCRIPT), "hook_event_name": LIMIT_HOOKS.BEFORE_TOOL_EVENT}
        guard = self.command(result, LIMIT_HOOKS.GUARD_SCRIPT)
        blocked = self.run_hook(result, guard, worker_event)
        self.assert_denied(blocked, LIMIT_RULES.GUARD_TEXT)
        main_event = {key: value for key, value in worker_event.items() if key not in ("agent_id", "agent_type")}
        self.assertEqual(self.run_hook(result, guard, main_event).stdout, "")
        limits = self.command(result, LIMIT_HOOKS.LIMITS_SCRIPT)
        self.assert_denied(self.run_hook(result, limits, worker_event), "Turn limit reached")
        unlimited_event = dict(worker_event, agent_type=f"worker-{LARGEST}")
        self.assertEqual(self.run_hook(result, limits, unlimited_event).stdout, "")
        finished_event = dict(unlimited_event, hook_event_name=LIMIT_HOOKS.AFTER_TOOL_EVENTS[-1])
        noted = self.run_hook(result, limits, finished_event)
        self.assertEqual((noted.returncode, noted.stderr), (0, ""))
        output = json.loads(noted.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], finished_event["hook_event_name"])
        self.assertIn("305", output["additionalContext"])
        self.assertEqual(self.run_hook(result, limits, finished_event).stdout, "")

    def test_the_hook_of_a_brief_notes_a_missing_part_to_the_main_agent_and_passes_a_whole_brief(self) -> None:
        result = self.wire({})
        worker = f"worker-{MIDDLE}"
        lines = [f"{name}: pack the tent." for name in LIMIT_RULES.BRIEF_PARTS]
        event = {"session_id": SESSION_ID, "transcript_path": str(SESSION_TRANSCRIPT), "hook_event_name": LIMIT_HOOKS.TOOL_RAN_EVENT, "tool_name": LIMIT_HOOKS.LAUNCH_TOOL}
        command = self.command(result, LIMIT_HOOKS.BRIEF_SCRIPT)
        noted = self.run_hook(result, command, {**event, "tool_input": {"subagent_type": worker, "prompt": "\n".join(lines[1:])}})
        self.assertEqual((noted.returncode, noted.stderr), (0, ""))
        self.assertEqual(json.loads(noted.stdout)["hookSpecificOutput"]["additionalContext"], LIMIT_RULES.MISSING_PARTS_NOTE.format(worker=worker, parts=LIMIT_RULES.BRIEF_PARTS[0]))
        passed = self.run_hook(result, command, {**event, "tool_input": {"subagent_type": worker, "prompt": "\n".join(lines)}})
        self.assertEqual((passed.returncode, passed.stdout, passed.stderr), (0, "", ""))

    def test_no_hook_of_the_limits_stops_a_call_when_the_engine_is_gone(self) -> None:
        result = self.wire({}, limits=every_tier(turns=2))
        self.engine.rename(self.root / "moved-engine")
        scripts = {LIMIT_HOOKS.BRIEF_SCRIPT: LIMIT_HOOKS.TOOL_RAN_EVENT, LIMIT_HOOKS.GUARD_SCRIPT: LIMIT_HOOKS.BEFORE_TOOL_EVENT, LIMIT_HOOKS.LIMITS_SCRIPT: LIMIT_HOOKS.BEFORE_TOOL_EVENT}
        for script, event in scripts.items():
            with self.subTest(script=script):
                command = self.command(result, script)
                self.assertIn(command, commands_of(self.written_settings(result), event))
                done = self.run_hook(result, command, {})
                self.assertEqual((done.returncode, done.stdout), (0, ""))
                self.assertEqual(done.stderr, "")


class DefinitionLoadsTest(unittest.TestCase):
    def test_each_definition_states_its_body_as_one_load_of_a_definition(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(os.path.realpath(temporary.name))
        writer = Writer(root / "wired", brand=BRAND, profile="camping")
        issues, handoffs = Issues(), Handoffs()
        handoffs.hand(WORKER_PART, {"content_type": "notes", "text": NOTES_TEXT}, MODULE_KEY)
        facts = SessionFacts(
            places=places_of(root / "camping", root / "engine", {MODULE_KEY: MODULE_FOLDER}),
            wired_folder=str(writer.wired_folder),
            profile=ProfileFacts("camping", str(root / "camping")),
            project_profile=None,
            modules=(ModuleFacts(MODULE_KEY, str(MODULE_FOLDER)),),
            brand=BRAND,
            platform="linux",
            envs=SessionEnvs({}, frozenset()),
            issues=issues,
            handoffs=handoffs,
            amender=Amender([], [MODULE_KEY], issues),
            limits=stock_limits(),
        )
        options = {**DEFAULT_OPTIONS, "tiers": {**DEFAULT_OPTIONS["tiers"], "tier_content_types": {tier: ["notes"] for tier in WORKER_TIERS}}}
        module = SimpleNamespace(key=MODULE_KEY, folder=str(MODULE_FOLDER), settings=options, declaration=SimpleNamespace(default_settings=DEFAULT_OPTIONS))
        DEFINITIONS.write_worker_definitions(context_for(facts, module, "write_worker_definitions", PHASE_WRITE, writer))
        loads = {load.path: load for load in writer.measured_loads()}
        self.assertEqual(set(loads), set(WORKER_FILES.values()) | {DEFINITIONS.EXPLORER_FILE})
        self.assertEqual(len(loads), len(writer.measured_loads()))
        report_limit = stock_limits()["workers"]["report"]
        leads = {**{path: WORKER_LEADS.worker_lead(report_limit) for path in WORKER_FILES.values()}, DEFINITIONS.EXPLORER_FILE: WORKER_LEADS.explorer_lead(report_limit)}
        for path, lead in leads.items():
            with self.subTest(path=path):
                self.assertEqual((loads[path].part, loads[path].size), (PART_ALWAYS_ON, len(f"{lead}\n\n{NOTES_TEXT}")))
                self.assertEqual((loads[path].content_type, loads[path].kind), (DEFINITIONS.DEFINITION_CONTENT_TYPE, DEFINITIONS.DEFINITION_KIND))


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
