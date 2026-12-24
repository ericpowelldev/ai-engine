"""load_order.py: print what is in effect for a profile, writing nothing: the issues of resolving, its chain of profiles, a project's profile laid over it, each module in load order with its description, its features, and its settings, every limit on content with the file that sets it, the entries that do not load, the flow in effect, the agent's settings of the session's brand with their module, and the envs with each secret hidden.

Without `--profile`, it prints the session's profile, with the session's project's profile when none is given. The flow is the session value `flow` when the profile is the session's and it has one, else the `starting_flow` of the loaded module that handles the content-type `flows`. The agent's settings are those of the brand in the session's variables.

Usage: engine.py load-order [--profile <folder>] [--project-profile <folder>]
"""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Iterable, List, Mapping, Optional, Sequence

from baseline.features.entry.script_output import FAILURE_EXIT_CODE, say
from baseline.features.entry.script_session import ScriptSessionError, resolve_script_profile, script_engine_root, script_sessions_folder
from baseline.features.issues.issues import Issues, module_text
from baseline.features.launching.variables import BRAND_VARIABLE
from baseline.features.modules.declaration import FEATURES_KEY
from baseline.features.profiles.envs import ResolvedEnvs
from baseline.features.profiles.load_order import FIELD_PLACE
from baseline.features.profiles.loaded_modules import LoadedModule
from baseline.features.profiles.merge import leaf_paths
from baseline.features.profiles.profile_file import ProfileFile
from baseline.features.profiles.resolve import ResolvedProfile
from baseline.file_names import MODULE_FILE_NAME
from lib.forms.handed import is_text
from lib.forms.settings_document import DOCUMENT_PATH, ENFORCE_KEY, IGNORE_KEY, PATTERNS_KEY, SETTINGS_KEY, read_settings_document
from lib.options.setting_lines import setting_lines
from lib.sessions.flow import DEFAULT_FLOW, FLOW_VALUE_NAME, FLOWS_CONTENT_TYPE, STARTING_FLOW_OPTION, session_flow
from lib.sessions.values import DamagedValuesError, session_id_of

# CONSTANTS ---------------------------------------------------------------- #

SCRIPT_NAME = "load-order"
HIDDEN_TEXT = "(hidden)"
NONE_TEXT = "(none)"
ISSUES_TITLE = "Issues:"
LIMITS_TITLE = "Limits:"
FLOW_TITLE = "Flow:"
AGENT_SETTINGS_TITLE = "Agent settings:"
INDENT = "  "

# HELPERS ---------------------------------------------------------------- #


def _section(title: str, lines: Iterable[str]) -> str:
    """Give a section: its title, then its lines indented, or the none mark when it has none."""
    return "\n".join([title, *(f"{INDENT}{line}" for line in list(lines) or [NONE_TEXT])])


def _profile_line(profile: ProfileFile) -> str:
    """Give the line of one profile: its name and its folder."""
    return f"{profile.name}  [{profile.folder}]"


def _feature_lines(module: LoadedModule) -> List[str]:
    """List each feature of a module, in the order they run, with whether it is on and the file that says so."""
    declared_in = os.path.join(module.folder, MODULE_FILE_NAME)
    return [f"feature {name}: {'on' if on else 'off'}  [{module.setting_sources.get(f'{FEATURES_KEY}.{name}', declared_in)}]" for name, on in module.features.items()]


def _module_section(position: int, module: LoadedModule) -> str:
    """Give the section of one loaded module: its place in the load order with the file that sets it, its description, its features, and its settings in effect."""
    settings = {name: value for name, value in module.settings.items() if name != FEATURES_KEY}
    placed_by = module.entry.sources.get(FIELD_PLACE)
    title = f"{position}. {module_text(module.folder, module.label)}" + (f"  [{placed_by}]" if placed_by else "")
    switches = [] if module.entry.is_baseline else _feature_lines(module)
    description = [module.declaration.description] if module.declaration.description else []
    return _section(title, description + switches + setting_lines(settings, module.setting_sources))


def _env_lines(envs: ResolvedEnvs) -> List[str]:
    """List each env with the source of its value, a secret's value hidden."""
    return [f"{name} = {HIDDEN_TEXT if name in envs.secrets else json.dumps(envs.values[name], ensure_ascii=False)}  [{envs.sources.get(name, '')}]" for name in sorted(envs.values)]


def _session_flow_line(flow: str) -> str:
    """Give the line of the flow that the session value names."""
    return f"{flow}  [the session value {FLOW_VALUE_NAME}]"


def _starting_flow_line(flow: str, source: str) -> str:
    """Give the line of a flow that a module's option `starting_flow` names, with the module."""
    return f"{flow}  [{STARTING_FLOW_OPTION} of {source}]"


def _enforce_lines(settings: Mapping[str, Any], source: str) -> List[str]:
    """List each leaf of one `enforce` group's settings as `enforce <dotted path> = <value>`, in path order."""
    return [f"{ENFORCE_KEY} {line}" for line in setting_lines(settings, {path: source for path in leaf_paths(settings, "")})]


def _ignore_line(pattern: str, source: str) -> str:
    """Give the line of one pattern of an `ignore` group, with its module."""
    return f"{IGNORE_KEY} {pattern}  [{source}]"


def _session_flow_of(given_profile: Optional[str], environ: Mapping[str, str]) -> str:
    """Give the session value `flow` when the report is of the session's own profile, empty when a profile is given, no session is known, or the session has no flow, and say on standard error that a damaged values file is left unread."""
    session_id = session_id_of(environ)
    if given_profile or session_id is None:
        return ""
    try:
        return session_flow(script_sessions_folder(environ), session_id)
    except DamagedValuesError as error:
        say(SCRIPT_NAME, str(error))
        return ""
    except (ScriptSessionError, ValueError):
        return ""


# CORE - FLOW AND AGENT SETTINGS ---------------------------------------------------------------- #


def _flow_lines(modules: Sequence[LoadedModule], flow_of_session: str) -> List[str]:
    """Give the session's flow when it has one, else the starting flow of each loaded module that handles flows, with the module. A module whose option holds no name starts in the default flow."""
    if flow_of_session:
        return [_session_flow_line(flow_of_session)]
    lines = []
    for module in modules:
        if any(declared.get("name") == FLOWS_CONTENT_TYPE for declared in module.declaration.content_types):
            flow = module.settings.get(STARTING_FLOW_OPTION)
            lines.append(_starting_flow_line(flow if is_text(flow) else DEFAULT_FLOW, module_text(module.folder, module.label)))
    return lines


def _agent_setting_lines(modules: Sequence[LoadedModule], brand: str) -> List[str]:
    """Give, for each loaded module in load order, the lines of its settings document for the brand: what it enforces, then what it ignores; nothing with no brand."""
    lines: List[str] = []
    for module in modules if brand else ():
        document = read_settings_document(Path(module.folder, DOCUMENT_PATH.format(brand=brand)))
        source = module_text(module.folder, module.label)
        for group in document.enforce:
            lines += _enforce_lines(group[SETTINGS_KEY], source)
        for group in document.ignore:
            lines += [_ignore_line(pattern, source) for pattern in group[PATTERNS_KEY]]
    return lines


# CORE - LOAD ORDER REPORT ---------------------------------------------------------------- #


def render_load_order(resolved: ResolvedProfile, issues: Issues, flow_of_session: str, brand: str) -> str:
    """Render what is in effect for a resolved profile as plain text for a terminal, the issues first, so that the start of a long report shows what is wrong."""
    project = resolved.project_profile
    sections = [
        _section(ISSUES_TITLE, (f"{issue.source}: {issue.message}" for issue in issues)),
        _section("Profiles, from the engine's own to the launched one:", map(_profile_line, resolved.chain)),
        _section("Project's profile:", [_profile_line(project)] if project is not None else []),
        "Modules, in load order:",
        *(_module_section(position, module) for position, module in enumerate(resolved.modules, start=1)),
        _section(LIMITS_TITLE, setting_lines(resolved.limits, resolved.limit_sources)),
        _section("Entries that do not load:", (f"{entry.path}: {entry.reason}  [{entry.file}]" for entry in resolved.skipped)),
        _section(FLOW_TITLE, _flow_lines(resolved.modules, flow_of_session)),
        _section(AGENT_SETTINGS_TITLE, _agent_setting_lines(resolved.modules, brand)),
        _section("Envs:", _env_lines(resolved.envs)),
    ]
    return "\n\n".join(sections) + "\n"


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Read the arguments: optionally a profile's folder and a project's profile folder."""
    parser = argparse.ArgumentParser(prog=f"engine.py {SCRIPT_NAME}", description="Print what is in effect for a profile.", allow_abbrev=False)
    parser.add_argument("--profile", help="the profile's folder, in place of the session's")
    parser.add_argument("--project-profile", help="a project's profile folder to lay over the profile")
    return parser.parse_args(list(argv))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv: Optional[Sequence[str]] = None, environ: Optional[Mapping[str, str]] = None, engine_root: Optional[str] = None) -> int:
    """Print the report and give 0, or print why the profile cannot be read and give 1."""
    arguments = parse_arguments(sys.argv[1:] if argv is None else argv)
    environ = os.environ if environ is None else environ
    issues = Issues()
    try:
        resolved = resolve_script_profile(environ, script_engine_root(environ, engine_root), issues, arguments.profile, arguments.project_profile)
    except ScriptSessionError as error:
        say(SCRIPT_NAME, str(error))
        return FAILURE_EXIT_CODE
    sys.stdout.write(render_load_order(resolved, issues, _session_flow_of(arguments.profile, environ), environ.get(BRAND_VARIABLE, "")))
    return 0


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    raise SystemExit(main())
