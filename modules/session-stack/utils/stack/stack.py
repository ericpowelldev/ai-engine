"""stack.py: print the stack of a profile as the engine resolves it: its chain of profiles, a project's profile laid over it, the modules in load order, the entries that do not load, the flow, each module's settings in effect with the source of each value, the agent settings of the session's brand with their module, the envs with each secret hidden, and the issues of resolving. It writes nothing.

The profile is the one given with `--profile`, else the session's. A project's profile is the one given with `--project-profile`, else the session's when the profile is the session's too. The flow is the session value `flow` when the profile is the session's, else the `default_flow` of the loaded module that handles the content-type `flows`. The agent settings are those of the brand in `ENGINE_BRAND`.

Usage: engine.py run <module path> stack [--profile <folder>] [--project-profile <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, List, Mapping, Optional, Sequence

from baseline.connectors.wiring_load import WIRING_FOLDER_NAME
from baseline.issues.issues import Issues, module_text
from baseline.launching.variables import BRAND_VARIABLE
from baseline.profiles.merge import leaf_paths
from baseline.profiles.profile_file import ProfileFile
from baseline.profiles.resolve import LoadedModule, ResolvedEnvs, ResolvedProfile
from baseline.scripts.script_output import USAGE_EXIT_CODE, say
from baseline.scripts.script_session import ScriptSessionError, resolve_script_profile, script_engine_root, session_state_folder
from lib.forms.handed import is_text
from lib.forms.settings_document import ENFORCE_KEY, IGNORE_KEY, PATTERNS_KEY, SETTINGS_KEY, document_path, read_settings_document
from lib.options.stack_lines import HIDDEN_TEXT, StackSection, render_stack, setting_lines
from lib.sessions.flow import DEFAULT_FLOW_OPTION, FLOW_VALUE_NAME, FLOWS_CONTENT_TYPE, session_flow
from lib.sessions.values import session_id_of

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "stack"

FLOW_TITLE = "Flow:"
AGENT_SETTINGS_TITLE = "Agent settings:"

# HELPERS ---------------------------------------------------------------- #


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the command line of `stack`."""
    parser = argparse.ArgumentParser(prog=SCRIPT_NAME, description="Print the stack of a profile, writing nothing.")
    parser.add_argument("--profile", help="the profile's folder, in place of the session's")
    parser.add_argument("--project-profile", help="a project's profile folder to lay over the profile")
    return parser.parse_args(list(argv))


def profile_line(profile: ProfileFile) -> str:
    """Give the line of one profile: its name and its folder."""
    return f"{profile.name}  [{profile.folder}]"


def env_lines(envs: ResolvedEnvs) -> List[str]:
    """List each env as `name = value  [source]` in name order, a secret's value hidden."""
    return [
        f"{name} = {HIDDEN_TEXT if name in envs.secrets else json.dumps(envs.values[name], ensure_ascii=False)}  [{envs.sources.get(name, '')}]"
        for name in sorted(envs.values)
    ]


def session_flow_line(flow: str) -> str:
    """Give the line of the flow that the session value names."""
    return f"{flow}  [the session value {FLOW_VALUE_NAME}]"


def default_flow_line(flow: str, source: str) -> str:
    """Give the line of a flow that a module's option `default_flow` names, with the module."""
    return f"{flow}  [{DEFAULT_FLOW_OPTION} of {source}]"


def ignore_line(pattern: str, source: str) -> str:
    """Give the line of one pattern of an `ignore` group, with its module."""
    return f"{IGNORE_KEY} {pattern}  [{source}]"


def enforce_lines(settings: Mapping[str, Any], source: str) -> List[str]:
    """List each leaf of one `enforce` group's settings as `enforce <dotted path> = <value>  [<source>]`, in path order."""
    return [f"{ENFORCE_KEY} {line}" for line in setting_lines(settings, {path: source for path in leaf_paths(settings, "")})]


def session_flow_of(given_profile: Optional[str], environ: Mapping[str, str]) -> str:
    """Give the session value `flow` when the stack is of the session's own profile, empty when a profile is given, no session is known, or the session has no flow."""
    session_id = session_id_of(environ)
    if given_profile or session_id is None:
        return ""
    try:
        state_folder = session_state_folder(environ)
    except ScriptSessionError:
        return ""
    return session_flow(state_folder, session_id)


# CORE - STACK SECTIONS ---------------------------------------------------------------- #


def flow_lines(modules: Sequence[LoadedModule], session_flow: str) -> List[str]:
    """Give the lines of the flow: the session value `flow` when there is one, else the `default_flow` of the loaded module that handles the content-type `flows`, when it is a text with something in it."""
    if session_flow:
        return [session_flow_line(session_flow)]
    return [
        default_flow_line(module.settings[DEFAULT_FLOW_OPTION], module_text(module.folder, module.label))
        for module in modules
        if any(declared.get("name") == FLOWS_CONTENT_TYPE for declared in module.declaration.content_types) and is_text(module.settings.get(DEFAULT_FLOW_OPTION))
    ]


def agent_setting_lines(modules: Sequence[LoadedModule], brand: str) -> List[str]:
    """Give the lines of the agent settings of a brand: for each loaded module in load order, each leaf of its valid `enforce` groups' settings, then each pattern of its valid `ignore` groups, with the module; nothing with no brand."""
    lines: List[str] = []
    for module in modules if brand else ():
        document = read_settings_document(document_path(module.folder, WIRING_FOLDER_NAME, brand))
        if document is None:
            continue
        source = module_text(module.folder, module.label)
        for group in document.enforce:
            lines += enforce_lines(group[SETTINGS_KEY], source)
        for group in document.ignore:
            lines += [ignore_line(pattern, source) for pattern in group[PATTERNS_KEY]]
    return lines


def stack_sections(resolved: ResolvedProfile, issues: Issues, session_flow: str, brand: str) -> List[StackSection]:
    """Build the sections of the stack from a resolved profile, the issues of resolving it, the session value `flow`, and the session's brand."""
    project = resolved.project_profile
    sections = [
        StackSection("Profiles, from the engine's own to the launched one:", tuple(profile_line(profile) for profile in resolved.chain)),
        StackSection("Project's profile:", (profile_line(project),) if project is not None else ()),
        StackSection("Modules, in load order:", tuple(module_text(module.folder, module.label) for module in resolved.modules)),
        StackSection("Entries that do not load:", tuple(f"{entry.path}: {entry.reason}  [{entry.file}]" for entry in resolved.skipped)),
        StackSection(FLOW_TITLE, tuple(flow_lines(resolved.modules, session_flow))),
    ]
    sections += [StackSection(f"Settings of {module_text(module.folder, module.label)}:", tuple(setting_lines(module.settings, module.setting_sources))) for module in resolved.modules]
    sections.append(StackSection(AGENT_SETTINGS_TITLE, tuple(agent_setting_lines(resolved.modules, brand))))
    sections.append(StackSection("Envs:", tuple(env_lines(resolved.envs))))
    sections.append(StackSection("Issues of resolving:", tuple(f"{issue.source}: {issue.message}" for issue in issues)))
    return sections


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None) -> int:
    """Print the stack of the profile that the arguments or the session name, or print why it cannot and give 2."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    engine_root = script_engine_root(environ, engine_root)
    issues = Issues()
    try:
        resolved = resolve_script_profile(environ, engine_root, issues, arguments.profile, arguments.project_profile)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return USAGE_EXIT_CODE
    print(render_stack(stack_sections(resolved, issues, session_flow_of(arguments.profile, environ), environ.get(BRAND_VARIABLE, ""))), end="")
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
