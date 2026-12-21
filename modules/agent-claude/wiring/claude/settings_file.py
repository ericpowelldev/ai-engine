"""Last connector: merges the settings entries that the wiring for Claude of any module hands, writes Claude's settings file once with a copy of it beside it, and hands the written settings."""

# IMPORTS ---------------------------------------------------------------- #

from typing import List, Optional, Tuple

from lib.files.files import render_json_object

from .settings_merge import SettingsEntry, merge_entries

# CONSTANTS ---------------------------------------------------------------- #

# The handed form of a settings entry: `{"settings": <object>, "replace": [<dotted path of a list>, ...]}`, `replace` being optional.
SETTINGS_HANDOFF = "claude_settings"
# The handed form of the written settings: `{"path": <path in the wired folder>, "settings": <object>}`.
SETTINGS_WRITTEN_HANDOFF = "claude_settings_written"

SETTINGS_FILE = "settings.json"
# The copy of the settings the file was last written from, which a module that reports outside changes compares the file with.
SETTINGS_COPY_FILE = "written-settings.json"
SETTINGS_KEY = "settings"
REPLACE_KEY = "replace"
ENTRY_KEYS = (REPLACE_KEY, SETTINGS_KEY)

# HELPERS ---------------------------------------------------------------- #


def entry_problem(value: object) -> Optional[str]:
    """Return what keeps a handed value from being a settings entry, or None."""
    if not isinstance(value, dict) or not isinstance(value.get(SETTINGS_KEY), dict):
        return f"is no object with an object under {SETTINGS_KEY}"
    unknown = sorted(str(key) for key in value if key not in ENTRY_KEYS)
    if unknown:
        return f"has {unknown[0]!r}, which a settings entry does not have"
    replace = value.get(REPLACE_KEY, [])
    if not isinstance(replace, list) or not all(isinstance(path, str) and path for path in replace):
        return f"has a {REPLACE_KEY} that is no list of dotted paths"
    return None


def handed_values(context) -> List[Tuple[object, str]]:
    """Give each value handed under the settings handoff with the source that names it in an issue (the module that handed it and the entry's position), in the order handed: by phase, then by load order."""
    handed = context.handoffs.get_with_modules(SETTINGS_HANDOFF)
    return [(value, f"{context.issues.module_source(module)}, handoff {SETTINGS_HANDOFF}, entry {position}") for position, (value, module) in enumerate(handed, start=1)]


def settings_entries(context) -> List[SettingsEntry]:
    """Read the handed settings entries, each value that is none being an issue and left out."""
    entries: List[SettingsEntry] = []
    for value, source in handed_values(context):
        problem = entry_problem(value)
        if problem is not None:
            context.issues.add(source, f"the value {problem}, so it is left out")
            continue
        entries.append(SettingsEntry(source, value[SETTINGS_KEY], tuple(value.get(REPLACE_KEY, []))))
    return entries


# CORE - SETTINGS FILE WRITING ---------------------------------------------------------------- #


def write_settings_file(context) -> None:
    """Merge the handed settings entries in order, report each problem of the merge, write the settings file and its copy with the same text, and hand the written settings. No entry writes neither file."""
    entries = settings_entries(context)
    if not entries:
        return
    merged = merge_entries(entries)
    for source, message in merged.problems:
        context.issues.add(source, message)
    text = render_json_object(merged.settings)
    context.writer.write(SETTINGS_FILE, text)
    context.writer.write(SETTINGS_COPY_FILE, text)
    context.handoffs.hand(SETTINGS_WRITTEN_HANDOFF, {"path": SETTINGS_FILE, "settings": merged.settings})
