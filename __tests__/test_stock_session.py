"""End-to-end test of a session on every stock module through one brand's wiring, in a temporary engine root and a temporary home, with only a fake agent program and the tools the entry script needs on the path: create a profile, start its launcher in a project whose profile is laid over it, run the agent's actions as the agent would run them, and unwire everything."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

from baseline.__tests__.engine_test_helpers import ENGINE_SOURCE_ROOT, check_machine_is_unnoted, files_under, link_engine_parts, profile_parts, session_env_file_variable, started_file, stock_brand, wiring_file, write_json, write_program, write_text
from baseline.features.content.item_feature import is_item_on
from baseline.file_names import (
    AI_FOLDER_NAME,
    BASELINE_FOLDER_NAME,
    ENGINE_BIN_FOLDER_NAME,
    ENGINE_VERSION_FILE_NAME,
    LIB_FOLDER_NAME,
    LOCAL_FOLDER_NAME,
    MODULES_FOLDER_NAME,
    PROFILE_FILE_NAME,
    PROFILES_FOLDER_NAME,
    PROJECT_PROFILE_FOLDER_NAME,
    PROJECTS_FOLDER_NAME,
    TEMPLATES_FOLDER_NAME,
    WIRING_LOG_PATH,
)
from baseline.features.issues.issues import Issues
from baseline.features.launching.variables import PROJECT_PROFILE_FOLDER_VARIABLE
from baseline.features.profiles.resolve import resolve_profile_folder
from baseline.features.entry.script_output import START_FAILURE_EXIT_CODE
from baseline.features.wired_folder.location import wired_folder_of
from baseline.features.wired_folder.log import read_log
from baseline.features.wired_folder.places import read_places
from lib.__tests__.environments import system_variables
from lib.documents.item import README_FILE
from lib.forms.orientation_report_part import script_part_words
from lib.forms.worker_tiers import WORKER_TIERS
from lib.names.names import path_key
from lib.runs.runs import ENTRY_SCRIPT_FILE_NAME, WIRED_OPTION, run_line
from lib.runs.shell import find_bash
from lib.runs.text_streams import STREAM_ENCODING
from lib.sessions.values import SESSION_ID_VARIABLE

# CONSTANTS ---------------------------------------------------------------- #

BRAND = stock_brand()
PROFILE_NAME = "bakery"
PROJECT_NAME = "shop"
SESSION_ID = "session-1"
# The session that no launcher started, with every variable of the engine taken out of the agent's environment.
UNLAUNCHED_SESSION_ID = "session-2"
ENGINE_VARIABLE_PREFIX = "ENGINE_"
FIXTURE_MODULE = Path(__file__).resolve().parents[1] / "__fixtures__" / "stock" / "orders"
LINKED_PARTS = (BASELINE_FOLDER_NAME, LIB_FOLDER_NAME, TEMPLATES_FOLDER_NAME, MODULES_FOLDER_NAME, PROFILES_FOLDER_NAME, ENGINE_VERSION_FILE_NAME, ENTRY_SCRIPT_FILE_NAME)
# The shell that runs the agent's actions.
BASH = find_bash()
STARTUP_TEXT_BEFORE = "# a line of the architect's own\nexport GREETING=hello\n"
TIMEOUT_SECONDS = 60
# A file of the project that the fixture's activity governs by its file pattern.
GOVERNED_FILE = "cakes/wedding.md"
PROJECT_PROMPT_LINE = "Name the cake's tiers before you work on a file."
# The flow of the fixture module, which a session selects.
FLOW_NAME = "order"
VALUES_PART_NAME = "values"
# The hang check's wait, short enough that its watcher wakes the session during the test.
HANG_SECONDS = 1
BACKGROUND_COMMAND = "bake-timer"
# The status line's input, as the agent gives it.
MODEL_NAME = "Model Test"
CONTEXT_WINDOW = {"used_percentage": 42, "context_window_size": 200000, "total_input_tokens": 84000}

# The modules whose actions the settings file starts at the agent's events, a watcher counted to the module that brings it.
EVENT_MODULES = {"agent-claude", "content", "request-reminders", "session", "statusline", "usage", "workers"}
CONTENT_MODULE = "content"
FLOWS_MODULE = "flows"
ATLAS_MODULE = "atlas"
SESSION_MODULE = "session"
STATUS_LINE_MODULE = "statusline"
WORKERS_MODULE = "workers"

# A stock module's name in a profile is this prefix and its folder's name.
STOCK_NAME_PREFIX = "engine-"
LOADS_SCRIPT = "loads"
FLOW_SELECT_SCRIPT = "select"
# The content-type of the loads of the skills that a module brings as skill items.
SKILLS_CONTENT_TYPE = "skills"
STOCK_MODULES_FOLDER = ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME
CONTENT_KEY = path_key(STOCK_MODULES_FOLDER / CONTENT_MODULE)
SESSION_KEY = path_key(STOCK_MODULES_FOLDER / SESSION_MODULE)
STATUS_LINE_KEY = path_key(STOCK_MODULES_FOLDER / STATUS_LINE_MODULE)

# A fake agent: writes its environment as JSON to the file named by its first argument.
FAKE_AGENT = '#!{python}\nimport json, os, sys\nopen(sys.argv[1], "w").write(json.dumps(dict(os.environ)))\n'
# A program of the temporary path that starts one of the machine.
PROGRAM_WRAPPER = '#!/bin/sh\nexec "{program}" "$@"\n'
ANSI_CODE = re.compile(r"\x1b\[[0-9;]*m")
NO_BREAK_SPACE = "\xa0"
EXPORT_LINE = re.compile(r"^export (\w+)=(\S+)$")
CODE_SPAN = re.compile(r"`([^`]+)`")
# The start of a command line whose first word is a whole path, in quotes or not, with a drive on Windows.
WHOLE_PATH_START = re.compile(r"""["']?(?:[A-Za-z]:[\\/]|/)""")
# The programs whose use in a command line of the wired content needs an allow rule or a read-only exemption of the agent.
SHELL_PROGRAMS = ("bash", "cat", "cd", "cp", "curl", "echo", "find", "git", "grep", "head", "ls", "mkdir", "mv", "node", "npm", "pip", "python", "python3", "rg", "rm", "sed", "sh", "tail", "touch", "wc")

# HELPERS ---------------------------------------------------------------- #


def wiring_files(wanted: Sequence[Tuple[str, str, str, str]]) -> Dict[str, ModuleType]:
    """Import files of the wiring of stock modules, each given as its module, its feature, its wiring folder, and its file. They are given by file name."""
    return {file: wiring_file(ENGINE_SOURCE_ROOT / MODULES_FOLDER_NAME / module, feature, folder, file) for module, feature, folder, file in wanted}


def script_file(path: Path) -> ModuleType:
    """Import a script file of a stock module by its path."""
    spec = importlib.util.spec_from_file_location(f"stock_session_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def plain(text: str) -> str:
    """Give a text without its terminal color codes, with each no-break space, which the status line puts between the words of a group, as a space."""
    return ANSI_CODE.sub("", text).replace(NO_BREAK_SPACE, " ")


def shell_command_lines(text: str) -> List[str]:
    """Give each line of a document that reads as a shell command: a line of a code fence or a span in backticks of two words or more, whose first word is a program of SHELL_PROGRAMS or a whole path, with the quotes of the first word kept."""
    in_fence = False
    candidates: List[str] = []
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        elif in_fence:
            candidates.append(line.strip())
        else:
            candidates += CODE_SPAN.findall(line)
    return [candidate for candidate in candidates if len(candidate.split()) > 1 and (WHOLE_PATH_START.match(candidate) or candidate.split()[0] in SHELL_PROGRAMS)]


def allow_pattern_matches(pattern: str, line: str) -> bool:
    """Tell whether a Bash allow rule's pattern matches a command line: a star stands for any text."""
    return re.fullmatch(".*".join(re.escape(part) for part in pattern.split("*")), line) is not None


def command_modules(command: str) -> List[str]:
    """Give the keys of the modules whose script a command of the settings file starts: the key of the module's folder after the wired folder, and for the wake adapter, the watcher's module too, its last word."""
    words = shlex.split(command)
    module = path_key(words[words.index(WIRED_OPTION) + 2])
    return [module, words[-1]] if words[words.index(WIRED_OPTION) + 3] == "wake" else [module]


def denials(runs: Sequence[subprocess.CompletedProcess]) -> List[str]:
    """Give the reason of each run of a hook that denied the call of a tool."""
    answers = [json.loads(run.stdout).get("hookSpecificOutput", {}) for run in runs if run.stdout.strip()]
    return [answer["permissionDecisionReason"] for answer in answers if answer.get("permissionDecision") == "deny"]


def hooks_of(settings: Mapping, event: str, tool: str = "") -> Iterator[dict]:
    """Give each hook of an event in the settings file, only those whose matcher matches the tool when a tool is given."""
    for group in settings["hooks"].get(event, []):
        if tool and group.get("matcher") and not re.fullmatch(group["matcher"], tool):
            continue
        yield from group["hooks"]


# HELPERS - LOADED FILES ---------------------------------------------------------------- #

FILES = wiring_files(
    [
        ("agent-claude", "launching", BRAND, "connectors"),
        ("agent-claude", "always_on", BRAND, "always_on_file"),
        ("agent-claude", "settings", BRAND, "settings_file"),
        ("agent-claude", "skills", BRAND, "skill_files"),
        (CONTENT_MODULE, "on_demand", "shared", "loading_files"),
        (WORKERS_MODULE, "tiers", BRAND, "worker_definitions"),
    ]
)
LAUNCH_FACTS = FILES["connectors"]
SKILL_FILES = FILES["skill_files"]
REPORT_PARTS_FILE = script_file(STOCK_MODULES_FOLDER / SESSION_MODULE / "features" / "orientation" / "parts_file.py")
STATUS_PARTS_FILE = script_file(STOCK_MODULES_FOLDER / STATUS_LINE_MODULE / "features" / "line" / "status_parts_file.py")
LOADS_FILE = script_file(STOCK_MODULES_FOLDER / CONTENT_MODULE / "features" / "budgets" / "loads_file.py")
PATTERN_FILE = script_file(STOCK_MODULES_FOLDER / CONTENT_MODULE / "features" / "on_demand" / "pattern_files.py")

# CORE - END-TO-END SESSION TESTS ---------------------------------------------------------------- #


class StockSessionTest(unittest.TestCase):
    """The whole session runs once, through the entry script, a launcher, and the commands of the settings file in subprocesses, and each test checks one part of what it left."""

    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.base = Path(os.path.realpath(temporary.name))
        cls.make_machine()
        cls.make_engine()
        cls.profile = cls.base / "profiles" / PROFILE_NAME
        cls.project = cls.base / "projects" / PROJECT_NAME
        cls.project_profile = cls.project / PROJECT_PROFILE_FOLDER_NAME
        cls.run_flow()

    # Setup //

    @classmethod
    def make_machine(cls) -> None:
        """Make the temporary home with its startup file, and the folder of programs that is the whole path: the fake agent, Python, and bash."""
        cls.home = cls.base / "home"
        cls.programs = cls.base / "programs"
        for folder in (cls.home, cls.programs):
            folder.mkdir()
        cls.startup_file = cls.home / ".zshrc"
        cls.startup_file.write_text(STARTUP_TEXT_BEFORE, encoding="utf-8")
        write_program(cls.programs / LAUNCH_FACTS.PROGRAM, FAKE_AGENT.format(python=sys.executable))
        write_program(cls.programs / "python3", PROGRAM_WRAPPER.format(program=sys.executable))
        write_program(cls.programs / "bash", PROGRAM_WRAPPER.format(program=BASH))
        cls.environment = {**system_variables(), "HOME": str(cls.home), "USERPROFILE": str(cls.home), "PATH": str(cls.programs), "SHELL": "/bin/zsh", "PYTHONDONTWRITEBYTECODE": "1"}

    @classmethod
    def make_engine(cls) -> None:
        """Make the temporary engine root of links to the real parts, with its own `.local/`, and stop unless its code names that root as the engine's root."""
        cls.engine = link_engine_parts(cls.base / "engine", LINKED_PARTS)
        cls.entry_script = cls.engine / ENTRY_SCRIPT_FILE_NAME
        cls.bin_folder = cls.engine / LOCAL_FOLDER_NAME / ENGINE_BIN_FOLDER_NAME
        command = [sys.executable, "-c", "from baseline.file_names import ENGINE_ROOT; print(ENGINE_ROOT)"]
        finished = subprocess.run(command, cwd=str(cls.base), env={**cls.environment, "PYTHONPATH": str(cls.engine)}, capture_output=True, encoding=STREAM_ENCODING, timeout=TIMEOUT_SECONDS)
        if finished.stdout.strip() != str(cls.engine):
            raise AssertionError(f"the engine's root is not the temporary one: {finished.stdout.strip()!r} {finished.stderr}")

    @classmethod
    def make_project(cls) -> None:
        """Make the project: an atlas with its own profile that changes a setting, a README, and a file that the fixture's activity governs."""
        configuration = {f"{STOCK_NAME_PREFIX}{ATLAS_MODULE}": {"options": {"project": PROJECT_NAME}}, f"{STOCK_NAME_PREFIX}{CONTENT_MODULE}": {"options": {"on_demand": {"prompt_line_text": PROJECT_PROMPT_LINE}}}}
        write_json(cls.project_profile / PROFILE_FILE_NAME, {"name": PROJECT_NAME, "configuration": configuration})
        write_text(cls.project / "README.md", "# The shop\n")
        write_text(cls.project / GOVERNED_FILE, "# A wedding cake\n")

    # Runs //

    @classmethod
    def run_words(cls, *words: str, cwd: Optional[Path] = None) -> subprocess.CompletedProcess:
        """Run the temporary engine's entry script with words, in the temporary environment."""
        return subprocess.run([sys.executable, str(cls.entry_script), *words], cwd=str(cwd or cls.base), env=cls.environment, capture_output=True, encoding=STREAM_ENCODING, timeout=TIMEOUT_SECONDS)

    @classmethod
    def launch(cls, cwd: Path, output_name: str) -> Dict[str, object]:
        """Start the profile's launcher in a folder, and give its exit code, its stderr, and the environment that the fake agent received."""
        output = cls.base / output_name
        finished = subprocess.run([str(started_file(cls.bin_folder / f"{BRAND}-{PROFILE_NAME}")), str(output)], cwd=str(cwd), env=cls.environment, capture_output=True, encoding=STREAM_ENCODING, timeout=TIMEOUT_SECONDS)
        seen = json.loads(output.read_text(encoding="utf-8")) if output.exists() else {}
        return {"code": finished.returncode, "stderr": finished.stderr, "environment": seen}

    @classmethod
    def act(cls, command: str, event: object = None, extra: Optional[Mapping[str, str]] = None) -> subprocess.CompletedProcess:
        """Run a command as the agent runs an action: by the shell, in the project, with the agent's environment and the session's exported values, and an event as JSON on standard input."""
        return cls.act_in({**cls.agent_environment, **cls.exported, **(extra or {})}, command, event)

    @classmethod
    def act_words(cls, words: Sequence[str]) -> subprocess.CompletedProcess:
        """Run an argument list as the orientation report runs a script part: with no shell, in the project, with the agent's environment and the session's exported values."""
        return subprocess.run(list(words), cwd=str(cls.project), env={**cls.agent_environment, **cls.exported}, stdin=subprocess.DEVNULL, capture_output=True, encoding=STREAM_ENCODING, timeout=TIMEOUT_SECONDS)

    @classmethod
    def act_in(cls, environment: Mapping[str, str], command: str, event: object = None) -> subprocess.CompletedProcess:
        """Run a command as the agent runs an action, by the shell, in the project, with an environment and an event as JSON on standard input."""
        stdin = "" if event is None else json.dumps(event)
        return subprocess.run([BASH, "-c", command], cwd=str(cls.project), env=dict(environment), input=stdin, capture_output=True, encoding=STREAM_ENCODING, timeout=TIMEOUT_SECONDS)

    # Flow //

    @classmethod
    def run_flow(cls) -> None:
        """Create the profile with the fixture module, launch it in the project and alone, run the session's actions, and unwire everything."""
        cls.profile.parent.mkdir()
        cls.created = cls.run_words("create-profile", "--folder", str(cls.profile), "--name", PROFILE_NAME)
        if cls.created.returncode:
            raise AssertionError(f"the profile was not created: {cls.created.stderr}")
        shutil.copytree(FIXTURE_MODULE, cls.base / MODULES_FOLDER_NAME / FIXTURE_MODULE.name)
        profile_file = cls.profile / PROFILE_FILE_NAME
        parts = profile_parts([{"path": f"../../{MODULES_FOLDER_NAME}/{FIXTURE_MODULE.name}"}])
        parts["configuration"] = {f"{STOCK_NAME_PREFIX}{WORKERS_MODULE}": {"options": {"hang_check": {"hang_seconds": HANG_SECONDS}}}}
        write_json(profile_file, {**json.loads(profile_file.read_text(encoding="utf-8")), **parts})
        cls.make_project()
        cls.registered = cls.run_words("register", str(cls.project_profile))

        cls.launched = cls.launch(cls.project, "launched-in-project.json")
        cls.launched_alone = cls.launch(cls.base, "launched-alone.json")
        cls.agent_environment = cls.launched["environment"]
        cls.wired_folder = Path(cls.agent_environment[LAUNCH_FACTS.CONFIG_FOLDER_VARIABLE])
        cls.alone_folder = Path(cls.launched_alone["environment"][LAUNCH_FACTS.CONFIG_FOLDER_VARIABLE])
        cls.read_wired_folder()
        cls.run_session()
        cls.run_unlaunched_session()
        check_machine_is_unnoted(cls.engine)
        cls.unwired = cls.run_words("unwire", "--all")

    @classmethod
    def read_wired_folder(cls) -> None:
        """Read what the launch in the project wrote: its files, log, places, settings, loads, and the profile as resolved."""
        cls.wired_files = files_under(cls.wired_folder)
        cls.wired_documents = {relative: (cls.wired_folder / relative).read_text(encoding="utf-8") for relative in cls.wired_files if relative.endswith(".md")}
        cls.log = read_log(cls.wired_folder / WIRING_LOG_PATH)
        cls.alone_log = read_log(cls.alone_folder / WIRING_LOG_PATH)
        cls.places = read_places(cls.wired_folder)
        cls.settings = json.loads((cls.wired_folder / FILES["settings_file"].SETTINGS_FILE).read_text(encoding="utf-8"))
        cls.resolved = resolve_profile_folder(str(cls.profile), str(cls.project_profile), str(cls.engine), str(cls.home), Issues(), environ={})
        cls.wrap_text = cls.wired_documents[SKILL_FILES.SKILL_PATH.format(name="wrap")]
        cls.idle_wrap_text = cls.wired_documents[SKILL_FILES.SKILL_PATH.format(name="idle-wrap")]
        content_folder = cls.places.wired_module_folder(CONTENT_KEY)
        cls.loads = LOADS_FILE.read_loads(cls.wired_folder / content_folder / LOADS_FILE.LOADS_FILE_NAME)["loads"]
        cls.pieces = PATTERN_FILE.read_patterns(cls.wired_folder / content_folder / FILES["loading_files"].GUARD_FILE_NAME)
        cls.report_parts = json.loads((cls.wired_folder / cls.places.wired_module_file(SESSION_KEY, REPORT_PARTS_FILE.PARTS_FILE_NAME)).read_text(encoding="utf-8"))["parts"]
        cls.status_parts = json.loads((cls.wired_folder / cls.places.wired_module_file(STATUS_LINE_KEY, STATUS_PARTS_FILE.PARTS_FILE_NAME)).read_text(encoding="utf-8"))
        cls.pointers = {name: (cls.wired_folder / SKILL_FILES.RULE_PATH.format(name=name)).read_text(encoding="utf-8") for name in cls.pieces}
        prompt_line = f"{content_folder}/{FILES['loading_files'].PROMPT_LINE_FILE_NAME}"
        cls.prompt_lines = [(folder / prompt_line).read_text(encoding="utf-8") for folder in (cls.wired_folder, cls.alone_folder)]

    @classmethod
    def run_session(cls) -> None:
        """Run the actions of a session's start, the report's script parts, the status line, a guarded edit before and after its piece loads, a watcher, and the budgets report."""
        cls.exported: Dict[str, str] = {}
        env_file = cls.base / "agent-env-file"
        env_file.write_text("", encoding="utf-8")
        start = {"hook_event_name": "SessionStart", "session_id": SESSION_ID, "cwd": str(cls.project), "source": "startup", "transcript_path": str(cls.base / "transcript.jsonl")}
        start_hooks = [hook for hook in hooks_of(cls.settings, "SessionStart") if not hook.get("asyncRewake")]
        cls.start_runs = [cls.act(hook["command"], start, {session_env_file_variable(BRAND): str(env_file)}) for hook in start_hooks]
        cls.exported = dict(match.groups() for match in map(EXPORT_LINE.match, env_file.read_text(encoding="utf-8").splitlines()) if match)
        cls.script_part_runs = {part["name"]: cls.act_words(script_part_words(cls.engine, cls.wired_folder, part)) for part in cls.report_parts if "script" in part}

        cls.selected = cls.act(run_line(cls.engine, cls.wired_folder, cls.engine / MODULES_FOLDER_NAME / FLOWS_MODULE, FLOW_SELECT_SCRIPT, [FLOW_NAME]))
        status_input = {"cwd": str(cls.project), "session_id": SESSION_ID, "model": {"display_name": MODEL_NAME}, "context_window": CONTEXT_WINDOW}
        without_identifier = {name: value for name, value in cls.agent_environment.items() if name != SESSION_ID_VARIABLE}
        cls.status_line = subprocess.run([BASH, "-c", cls.settings["statusLine"]["command"]], cwd=str(cls.project), env=without_identifier, input=json.dumps(status_input), capture_output=True, encoding=STREAM_ENCODING, timeout=TIMEOUT_SECONDS)
        cls.status_group_runs = {group["name"]: cls.act(group["command"], status_input) for group in cls.status_parts["groups"] if "command" in group}

        edit = {"hook_event_name": "PreToolUse", "session_id": SESSION_ID, "cwd": str(cls.project), "tool_name": "Edit", "tool_input": {"file_path": str(cls.project / GOVERNED_FILE)}}
        cls.edit_before = [cls.act(hook["command"], edit) for hook in hooks_of(cls.settings, "PreToolUse", "Edit")]
        cls.loaded_piece = next(iter(cls.pieces))
        skill = {"hook_event_name": "PostToolUse", "session_id": SESSION_ID, "cwd": str(cls.project), "tool_name": "Skill", "tool_input": {"skill": cls.loaded_piece}}
        cls.load_runs = [cls.act(hook["command"], skill) for hook in hooks_of(cls.settings, "PostToolUse", "Skill")]
        cls.edit_after = [cls.act(hook["command"], edit) for hook in hooks_of(cls.settings, "PreToolUse", "Edit")]

        stop = {**start, "hook_event_name": "Stop", "background_tasks": [{"id": BACKGROUND_COMMAND, "status": "running"}]}
        cls.wake_runs = [cls.act(hook["command"], stop) for hook in hooks_of(cls.settings, "Stop") if hook.get("asyncRewake")]
        cls.budgets_report = cls.act(run_line(cls.engine, cls.wired_folder, cls.engine / MODULES_FOLDER_NAME / CONTENT_MODULE, LOADS_SCRIPT))

    @classmethod
    def run_unlaunched_session(cls) -> None:
        """Run the actions of the settings file as in a session that no launcher started, its agent pointed at the wired folder alone: the session's start, the status line, and a guarded edit before and after its piece loads."""
        bare = {name: value for name, value in cls.agent_environment.items() if not name.startswith(ENGINE_VARIABLE_PREFIX)}
        env_file = cls.base / "unlaunched-env-file"
        env_file.write_text("", encoding="utf-8")
        start = {"hook_event_name": "SessionStart", "session_id": UNLAUNCHED_SESSION_ID, "cwd": str(cls.project), "source": "startup"}
        start_hooks = [hook for hook in hooks_of(cls.settings, "SessionStart") if not hook.get("asyncRewake")]
        start_runs = [cls.act_in({**bare, session_env_file_variable(BRAND): str(env_file)}, hook["command"], start) for hook in start_hooks]
        exported = dict(match.groups() for match in map(EXPORT_LINE.match, env_file.read_text(encoding="utf-8").splitlines()) if match)
        session = {**bare, **exported}
        status_input = {"cwd": str(cls.project), "session_id": UNLAUNCHED_SESSION_ID, "model": {"display_name": MODEL_NAME}, "context_window": CONTEXT_WINDOW}
        edit = {"hook_event_name": "PreToolUse", "session_id": UNLAUNCHED_SESSION_ID, "cwd": str(cls.project), "tool_name": "Edit", "tool_input": {"file_path": str(cls.project / GOVERNED_FILE)}}
        skill = {"hook_event_name": "PostToolUse", "session_id": UNLAUNCHED_SESSION_ID, "cwd": str(cls.project), "tool_name": "Skill", "tool_input": {"skill": cls.loaded_piece}}
        edit_before = [cls.act_in(session, hook["command"], edit) for hook in hooks_of(cls.settings, "PreToolUse", "Edit")]
        load_runs = [cls.act_in(session, hook["command"], skill) for hook in hooks_of(cls.settings, "PostToolUse", "Skill")]
        edit_after = [cls.act_in(session, hook["command"], edit) for hook in hooks_of(cls.settings, "PreToolUse", "Edit")]
        other_events = [event for event in cls.settings["hooks"] if event != "SessionStart"]
        every_run = {
            (event, hook["command"]): cls.act_in(session, hook["command"], {"hook_event_name": event, "session_id": UNLAUNCHED_SESSION_ID, "cwd": str(cls.project)})
            for event in other_events
            for hook in hooks_of(cls.settings, event)
        }
        cls.unlaunched = SimpleNamespace(
            every_run=every_run,
            environment=bare,
            start_runs=start_runs,
            exported=exported,
            status_line=cls.act_in(bare, cls.settings["statusLine"]["command"], status_input),
            edit_before=edit_before,
            load_runs=load_runs,
            edit_after=edit_after,
        )

    def bash_patterns(self) -> List[str]:
        """Give the pattern of each Bash allow rule of the settings file."""
        return [rule[len("Bash(") : -1] for rule in self.settings["permissions"]["allow"] if rule.startswith("Bash(")]

    # Tests: Wiring //

    def test_the_profile_is_created_and_launched_in_the_project_and_alone(self) -> None:
        self.assertEqual((0, ""), (self.created.returncode, self.created.stderr))
        self.assertEqual(0, self.registered.returncode, self.registered.stderr)
        for launched in (self.launched, self.launched_alone):
            self.assertEqual((0, ""), (launched["code"], launched["stderr"]))

    def test_the_wiring_loads_every_stock_module_not_marked_off_and_has_no_issue(self) -> None:
        self.assertEqual([], self.log.issues)
        self.assertEqual([], self.alone_log.issues)
        folders = [Path(module.folder).name for module in self.resolved.modules if not module.entry.is_baseline]
        skipped = [Path(entry.path).name for entry in self.resolved.skipped]
        stock = sorted(path.name for path in STOCK_MODULES_FOLDER.iterdir() if path.is_dir())
        self.assertEqual(stock, sorted(set(folders + skipped) - {FIXTURE_MODULE.name}))
        self.assertEqual(sorted(module.key for module in self.resolved.modules), sorted(self.places.module_folders))
        self.assertEqual(set(self.log.file_paths()) | {WIRING_LOG_PATH}, set(self.wired_files))

    def test_the_wired_folder_holds_every_skill_and_the_always_on_file_with_its_pieces(self) -> None:
        names = [
            readme.parent.name
            for module in self.resolved.modules
            for readme in Path(module.folder).glob(f"content/skills/*/{README_FILE}")
            if is_item_on(readme.parent, module.features, module.key, Issues())
        ]
        self.assertTrue(names)
        for name in names:
            self.assertIn(SKILL_FILES.SKILL_PATH.format(name=name), self.wired_files)
        instruction_file = FILES["always_on_file"].INSTRUCTION_FILE
        self.assertIn(instruction_file, self.wired_files)
        always_on_modules = {load["module"] for load in self.loads if load["path"] == instruction_file and load["part"] == "always_on"}
        self.assertGreater(len(always_on_modules), 1)

    def test_the_wired_wrap_holds_the_additions_of_the_flows_module_and_the_atlas_module_under_records(self) -> None:
        records = re.split(r"^## ", self.wrap_text, flags=re.M)[1:]
        records = next(part for part in records if part.startswith("Records"))
        added = [re.split(r"^## .*$", (STOCK_MODULES_FOLDER / module / "content" / "amendments" / "wrap.md").read_text(encoding="utf-8"), flags=re.M)[1].strip() for module in (FLOWS_MODULE, ATLAS_MODULE)]
        for addition in added:
            self.assertIn(addition, records)

    def test_the_wired_idle_wrap_holds_the_additions_of_the_flows_module_and_the_atlas_module(self) -> None:
        added = [re.split(r"^## .*$", (STOCK_MODULES_FOLDER / module / "content" / "amendments" / "idle-wrap.md").read_text(encoding="utf-8"), flags=re.M)[1].strip() for module in (FLOWS_MODULE, ATLAS_MODULE)]
        for addition in added:
            self.assertIn(addition, self.idle_wrap_text)

    def test_the_wired_entry_holds_the_addition_of_the_content_module(self) -> None:
        addition = re.split(r"^## .*$", (STOCK_MODULES_FOLDER / CONTENT_MODULE / "content" / "amendments" / "entry.md").read_text(encoding="utf-8"), flags=re.M)[1].strip()
        before_placeholder = addition.split("{{")[0]
        self.assertTrue(before_placeholder)
        self.assertIn(before_placeholder, self.wired_documents[SKILL_FILES.SKILL_PATH.format(name="entry")])

    def test_each_piece_loaded_on_demand_has_its_file_and_a_pointer_with_its_file_patterns(self) -> None:
        self.assertTrue(self.pieces)
        for name, patterns in self.pieces.items():
            self.assertIn(SKILL_FILES.SKILL_PATH.format(name=name), self.wired_files)
            for pattern in patterns:
                self.assertIn(pattern, self.pointers[name])

    def test_a_worker_is_written_for_every_tier_and_the_explorer(self) -> None:
        workers = FILES["worker_definitions"]
        for tier in WORKER_TIERS:
            self.assertIn(workers.WORKER_FILE.format(tier=tier), self.wired_files)
        self.assertIn(workers.EXPLORER_FILE, self.wired_files)

    def test_the_budgets_measure_the_definition_of_every_worker(self) -> None:
        workers = FILES["worker_definitions"]
        always_on_files = {load["path"] for load in self.loads if load["part"] == "always_on"}
        self.assertLessEqual({workers.EXPLORER_FILE, *(workers.WORKER_FILE.format(tier=tier) for tier in WORKER_TIERS)}, always_on_files)

    def test_the_settings_file_starts_the_actions_of_every_module_with_one_through_the_temporary_engine(self) -> None:
        commands = [hook["command"] for groups in self.settings["hooks"].values() for group in groups for hook in group["hooks"]] + [self.settings["statusLine"]["command"]]
        self.assertEqual({path_key(STOCK_MODULES_FOLDER / name) for name in EVENT_MODULES}, {module for command in commands for module in command_modules(command)})
        for command in commands:
            self.assertIn(f"{shlex.quote(sys.executable)} {shlex.quote(str(self.entry_script))} run ", command)

    def test_every_script_line_of_the_wired_content_is_allowed_to_run_alone_and_with_arguments(self) -> None:
        prefix = f"{shlex.quote(sys.executable)} {shlex.quote(str(self.entry_script))} run {WIRED_OPTION} {shlex.quote(str(self.wired_folder))} "
        start = re.compile(re.escape(prefix) + r"(\S+) ([\w./-]+)")
        lines = set()
        for relative, text in self.wired_documents.items():
            found = [prefix + " ".join(match.groups()) for match in start.finditer(text)]
            self.assertEqual(text.count(f"{shlex.quote(str(self.entry_script))} run "), len(found), relative)
            lines.update(found)
        self.assertTrue(lines)
        patterns = self.bash_patterns()
        for line in lines:
            for run in (line, f"{line} argument"):
                self.assertTrue(any(allow_pattern_matches(pattern, run) for pattern in patterns), run)

    def test_every_shell_command_line_of_the_wired_content_is_matched_by_an_allow_rule(self) -> None:
        patterns = self.bash_patterns()
        found = 0
        for relative, text in self.wired_documents.items():
            for line in shell_command_lines(text):
                found += 1
                self.assertTrue(any(allow_pattern_matches(pattern, line) for pattern in patterns), f"{relative}: {line}")
        self.assertTrue(found)

    # Tests: Session //

    def test_each_action_at_the_session_start_succeeds_and_the_session_identifier_is_exported(self) -> None:
        self.assertTrue(self.start_runs)
        for run in self.start_runs:
            self.assertEqual(0, run.returncode, run.stderr)
        self.assertEqual({SESSION_ID_VARIABLE: SESSION_ID}, self.exported)

    def test_the_orientation_report_prints_each_part_as_its_module_gives_it(self) -> None:
        report = "".join(run.stdout for run in self.start_runs)
        self.assertTrue(report.strip())
        for part in self.report_parts:
            run = self.script_part_runs.get(part["name"])
            text = part["text"] if run is None else run.stdout
            if run is not None:
                self.assertEqual(0, run.returncode, run.stderr)
            if text.strip():
                self.assertIn(f"## {part['name']}\n\n{text.strip()}", report)
            else:
                self.assertNotIn(f"## {part['name']}\n", report)
        self.assertEqual("", self.script_part_runs[VALUES_PART_NAME].stdout)
        self.assertNotIn(f"## {VALUES_PART_NAME}\n", report)

    def test_the_status_line_prints_the_folder_the_model_and_each_handed_group(self) -> None:
        self.assertEqual(0, self.selected.returncode, self.selected.stderr)
        self.assertEqual(0, self.status_line.returncode, self.status_line.stderr)
        line = plain(self.status_line.stdout)
        self.assertIn(PROJECT_NAME, line)
        self.assertIn(MODEL_NAME, line)
        self.assertTrue(self.status_group_runs)
        for name, run in self.status_group_runs.items():
            self.assertTrue(run.stdout.strip(), name)
            self.assertIn(plain(run.stdout).strip(), line)
        self.assertIn(FLOW_NAME.capitalize(), line)

    def test_a_guarded_edit_is_blocked_until_its_piece_is_loaded(self) -> None:
        [reason] = denials(self.edit_before)
        self.assertIn(self.loaded_piece, reason)
        self.assertEqual([0] * len(self.load_runs), [run.returncode for run in self.load_runs])
        self.assertTrue(self.load_runs)
        self.assertEqual([0] * len(self.edit_after), [run.returncode for run in self.edit_after])
        self.assertEqual([], denials(self.edit_after))

    def test_each_event_action_works_in_a_session_that_no_launcher_started(self) -> None:
        unlaunched = self.unlaunched
        self.assertFalse([name for name in unlaunched.environment if name.startswith(ENGINE_VARIABLE_PREFIX)])
        self.assertTrue(unlaunched.start_runs)
        for run in unlaunched.start_runs:
            self.assertEqual(0, run.returncode, run.stderr)
        self.assertEqual({SESSION_ID_VARIABLE: UNLAUNCHED_SESSION_ID}, unlaunched.exported)
        report = "".join(run.stdout for run in unlaunched.start_runs)
        for part in self.report_parts:
            run = self.script_part_runs.get(part["name"])
            if (part["text"] if run is None else run.stdout).strip():
                self.assertIn(f"## {part['name']}\n", report)
        self.assertNotIn(f"## {VALUES_PART_NAME}\n", report)
        self.assertEqual(0, unlaunched.status_line.returncode, unlaunched.status_line.stderr)
        self.assertIn(PROJECT_NAME, plain(unlaunched.status_line.stdout))
        self.assertEqual(1, len(denials(unlaunched.edit_before)))
        self.assertTrue(unlaunched.load_runs)
        self.assertEqual([0] * len(unlaunched.load_runs), [run.returncode for run in unlaunched.load_runs])
        self.assertEqual([0] * len(unlaunched.edit_after), [run.returncode for run in unlaunched.edit_after])
        self.assertEqual([], denials(unlaunched.edit_after))
        self.assertTrue(unlaunched.every_run)
        for (event, command), run in unlaunched.every_run.items():
            self.assertNotEqual(START_FAILURE_EXIT_CODE, run.returncode, f"{event}: {command}: {run.stderr}")

    def test_a_watcher_wakes_the_session_through_the_wake_adapter(self) -> None:
        woken = [run for run in self.wake_runs if run.returncode == 2]
        self.assertEqual(1, len(woken))
        self.assertIn(BACKGROUND_COMMAND, woken[0].stderr)

    def test_the_budgets_report_sees_a_skill_description_and_body_apart_and_a_background_document_as_a_body(self) -> None:
        self.assertEqual(0, self.budgets_report.returncode, self.budgets_report.stderr)
        parts_by_path: Dict[str, set] = {}
        for load in self.loads:
            if load["content_type"] == SKILLS_CONTENT_TYPE:
                parts_by_path.setdefault(load["path"], set()).add(load["part"])
        skill_files = {path for path in parts_by_path if Path(path).name == Path(SKILL_FILES.SKILL_PATH).name}
        self.assertTrue(skill_files)
        self.assertTrue(parts_by_path.keys() - skill_files)
        for path, parts in parts_by_path.items():
            self.assertEqual({"description", "body"} if path in skill_files else {"body"}, parts, path)
            self.assertEqual(len(parts), sum(f"{path}): " in line for line in self.budgets_report.stdout.splitlines()), path)

    def test_the_exempt_skills_are_exempt_in_the_loads(self) -> None:
        exempt = {SKILL_FILES.SKILL_PATH.format(name=name) for name in self.resolved.limits["general"]["exempt_skills"]}
        expected = exempt & {load["path"] for load in self.loads}
        self.assertTrue(expected)
        self.assertEqual(expected, {load["path"] for load in self.loads if load["exempt"]})

    # Tests: Project And Unwiring //

    def test_the_project_profile_is_laid_over_the_profile_when_the_launcher_starts_in_the_project(self) -> None:
        self.assertEqual(wired_folder_of(self.profile, BRAND, str(self.project_profile)), self.wired_folder)
        self.assertEqual(wired_folder_of(self.profile, BRAND), self.alone_folder)
        self.assertEqual(str(self.project_profile), self.agent_environment[PROJECT_PROFILE_FOLDER_VARIABLE])
        self.assertNotIn(PROJECT_PROFILE_FOLDER_VARIABLE, self.launched_alone["environment"])
        in_project, alone = self.prompt_lines
        self.assertIn(PROJECT_PROMPT_LINE, in_project)
        self.assertNotIn(PROJECT_PROMPT_LINE, alone)

    def test_unwiring_everything_leaves_the_startup_file_as_it_was_and_takes_back_the_launchers_and_wired_folders(self) -> None:
        self.assertEqual(0, self.unwired.returncode, self.unwired.stdout + self.unwired.stderr)
        self.assertEqual(STARTUP_TEXT_BEFORE, self.startup_file.read_text(encoding="utf-8"))
        self.assertFalse(self.bin_folder.exists())
        self.assertEqual([], files_under(self.profile / LOCAL_FOLDER_NAME / AI_FOLDER_NAME))
        self.assertEqual([], files_under(self.profile / LOCAL_FOLDER_NAME / PROJECTS_FOLDER_NAME))


if __name__ == "__main__":
    unittest.main()
