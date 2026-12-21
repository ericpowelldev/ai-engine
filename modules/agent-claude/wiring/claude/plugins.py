"""Last connector: installs into the wired folder each plugin that the written settings enable and the wired folder lacks, within a time budget, and records the failed attempts in a file of the wired folder that it writes through the writer."""

# IMPORTS ---------------------------------------------------------------- #

import datetime
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from lib.files.files import read_json_object, render_json_object
from lib.names.names import module_file_path
from lib.options.number_checks import is_positive_number
from lib.options.settings_file import OptionCheck, check_options

from .launch_facts import CONFIG_FOLDER_VARIABLE, PROGRAM
from .settings_file import SETTINGS_KEY, SETTINGS_WRITTEN_HANDOFF

# CONSTANTS ---------------------------------------------------------------- #

INSTALLED_FILE = "plugins/installed_plugins.json"
INSTALL_OPTION = "install_plugins"
BUDGET_OPTION = "plugin_install_seconds"
FAILURES_FILE = "plugin-failures.json"
FAILURES_KEY = "failures"
RETRY_NOTE = "Claude Code tries again by itself after the session starts."
NEXT_DAY_NOTE = "It is tried again the next day."

# The options of the installing, each by its check.
OPTION_CHECKS = {
    INSTALL_OPTION: OptionCheck(lambda value: isinstance(value, bool), "true or false"),
    BUDGET_OPTION: OptionCheck(is_positive_number, "a number above zero"),
}

# HELPERS ---------------------------------------------------------------- #


def today() -> datetime.date:
    """Give today's date."""
    return datetime.date.today()


def _monotonic() -> float:
    """Give a clock in seconds that never goes back, for the install budget."""
    return time.monotonic()


def _source(context) -> str:
    """Name this connector in an issue by its module and its name."""
    return f"{context.issues.module_source(context.module_key)}, connector {context.connector}"


def _read_object(path: Path) -> dict:
    """Read a JSON object from a file, giving an empty one when the file is missing or holds none."""
    try:
        return read_json_object(path)
    except (OSError, ValueError):
        return {}


def _installed_ids(wired_folder: Path) -> set:
    """Give the plugin ids that the wired folder's list of installed plugins holds."""
    plugins = _read_object(wired_folder / INSTALLED_FILE).get("plugins")
    return set(plugins) if isinstance(plugins, dict) else set()


def _enabled_plugins(settings: dict) -> List[str]:
    """Give the plugin ids, as `<plugin>@<marketplace>`, that `enabledPlugins` sets to true."""
    table = settings.get("enabledPlugins")
    if not isinstance(table, dict):
        return []
    return [name for name, value in table.items() if value is True and "@" in name]


def _marketplace_source(entry: Any) -> Optional[str]:
    """Give the argument of `marketplace add` for a declared marketplace, or None when the declaration names no source."""
    source = entry.get("source") if isinstance(entry, dict) else None
    if isinstance(source, str):
        return source
    if not isinstance(source, dict):
        return None
    kind = source.get("source")
    key = {"github": "repo", "directory": "path", "git": "url", "url": "url"}.get(kind)
    value = source.get(key) if key else None
    return value if isinstance(value, str) and value else None


def _run(arguments: List[str], wired_folder: Path, timeout: float) -> str:
    """Run the agent's program with the wired folder as its configuration folder, giving why it failed within the timeout in seconds, or an empty text when it succeeded."""
    program = shutil.which(PROGRAM)
    if program is None:
        return f"no `{PROGRAM}` program was found"
    environment = dict(os.environ)
    environment[CONFIG_FOLDER_VARIABLE] = str(wired_folder)
    try:
        result = subprocess.run([program] + arguments, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout)
    except subprocess.TimeoutExpired:
        return f"`{PROGRAM} {' '.join(arguments)}` took longer than {timeout:.3g} seconds"
    except OSError as error:
        return f"`{PROGRAM}` could not start ({error})"
    return f"`{PROGRAM} {' '.join(arguments)}` failed with exit code {result.returncode}" if result.returncode else ""


def _written_settings(context) -> Optional[dict]:
    """Give the settings of the last value handed as the written settings file, or None when none is handed."""
    for value in reversed(context.handoffs.get(SETTINGS_WRITTEN_HANDOFF)):
        if isinstance(value, dict) and isinstance(value.get(SETTINGS_KEY), dict):
            return value[SETTINGS_KEY]
    return None


def _checked_options(context) -> Dict[str, Any]:
    """Check the options of the installing, report each of the wrong form, and give the values, where each of the wrong form takes its default."""
    checked = check_options(context.options, OPTION_CHECKS, context.option_defaults)
    for problem in checked.problems:
        context.issues.add(context.issues.module_source(context.module_key), problem)
    return checked.values


def failures_path(module_key: str) -> str:
    """Give the path, relative to the wired folder, of the file that records the failed attempts, under this module's key."""
    return module_file_path(module_key, FAILURES_FILE)


def _read_failures(path: Path) -> Dict[str, str]:
    """Read the recorded failed attempts as plugin id to date, leaving out an entry that is not text."""
    failures = _read_object(path).get(FAILURES_KEY)
    if not isinstance(failures, dict):
        return {}
    return {plugin: day for plugin, day in failures.items() if isinstance(day, str)}


def _write_failures(context, failures: Dict[str, str]) -> None:
    """Write the failed attempts through the writer when there are any. With none, nothing is written, and the writer removes the file of the run before as stale."""
    if failures:
        context.writer.write(failures_path(context.module_key), render_json_object({FAILURES_KEY: dict(sorted(failures.items()))}))


def _add_marketplace(marketplace_entry: Any, wired_folder: Path, timeout: float) -> str:
    """Add a declared marketplace within the timeout, and give why it failed or an empty text."""
    source = _marketplace_source(marketplace_entry)
    if source is None:
        return "its marketplace declares no source that can be added"
    return _run(["plugin", "marketplace", "add", source], wired_folder, timeout)


def _install_each(context, missing: List[str], declared: dict, budget: float, failures: Dict[str, str]) -> None:
    """Install each missing plugin within one time budget, adding its declared marketplace once before the first of its plugins. A failure is a wiring issue and the next plugin goes on. A plugin that failed today is not tried, and when the budget is spent the plugins left are reported in one issue. Each failed or skipped plugin is recorded in `failures` with today's date."""
    wired_folder = context.writer.wired_folder
    source = _source(context)
    day = today().isoformat()
    deadline = _monotonic() + budget
    added: Dict[str, str] = {}
    unreached: List[str] = []
    for plugin in missing:
        if failures.get(plugin) == day:
            context.issues.add(source, f"the plugin {plugin} was not installed today, because an attempt failed or was skipped earlier today. {NEXT_DAY_NOTE}")
            continue
        marketplace = plugin.rpartition("@")[2]
        if deadline - _monotonic() <= 0:
            unreached.append(plugin)
            continue
        if marketplace in declared and marketplace not in added:
            added[marketplace] = _add_marketplace(declared[marketplace], wired_folder, deadline - _monotonic())
        failure = added.get(marketplace, "")
        if not failure and deadline - _monotonic() <= 0:
            unreached.append(plugin)
            continue
        failure = failure or _run(["plugin", "install", plugin], wired_folder, deadline - _monotonic())
        if failure:
            failures[plugin] = day
            context.issues.add(source, f"the plugin {plugin} was not installed: {failure}. {RETRY_NOTE} {NEXT_DAY_NOTE}")
        else:
            failures.pop(plugin, None)
    for plugin in unreached:
        failures[plugin] = day
    if unreached:
        context.issues.add(source, f"the plugin install time of {budget:g} seconds (option {BUDGET_OPTION}) was spent, so these plugins were not tried in this wiring: {', '.join(unreached)}. {NEXT_DAY_NOTE}")


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def install_plugins(context) -> None:
    """Outside a dry run and while the option `install_plugins` is on, install into the wired folder each plugin that the written settings enable and the wired folder lacks, and write the failed attempts through the writer. A dry run writes the recorded attempts back as they are."""
    recorded = _read_failures(context.writer.wired_folder / failures_path(context.module_key))
    if context.writer.dry_run:
        _write_failures(context, recorded)
        return
    settings = _written_settings(context)
    if settings is None:
        return
    options = _checked_options(context)
    if not options[INSTALL_OPTION]:
        return
    budget = float(options[BUDGET_OPTION])
    installed = _installed_ids(context.writer.wired_folder)
    missing = [plugin for plugin in _enabled_plugins(settings) if plugin not in installed]
    declared = settings.get("extraKnownMarketplaces")
    failures = {plugin: day for plugin, day in recorded.items() if plugin in missing}
    _install_each(context, missing, declared if isinstance(declared, dict) else {}, budget, failures)
    _write_failures(context, failures)
