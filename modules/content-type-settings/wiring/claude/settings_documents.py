"""The settings documents for Claude: the hand connector reads `wiring/claude/settings.json` of every loaded module in load order, hands each `enforce` group to Claude's settings file, and reports the settings changed outside the wiring; the last connector keeps a copy of the settings that the file is written from, for the next wiring's comparison."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path
from typing import List, Optional, Tuple

from baseline.connectors.wiring_load import WIRING_FOLDER_NAME
from baseline.wired_folder.log import fingerprint
from lib.files.files import read_json_object, render_json_object
from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, build_path_claim

from ..shared import compare, env_placeholders, merge
from ..shared.settings_document import DOCUMENT_FILE_NAME, SettingsDocument, document_path, read_settings_document

# TYPES ---------------------------------------------------------------- #

# A loaded module's settings document: the module's entry name and the document.
ModuleDocument = Tuple[str, SettingsDocument]

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>, "replace": [<dotted path>, ...]}`.
SETTINGS_HANDOFF = "claude_settings"
SETTINGS_KEY = "settings"
REPLACE_KEY = "replace"
ENTRY_KEYS = (REPLACE_KEY, SETTINGS_KEY)

# The settings file that Claude's wiring writes in the wired folder.
SETTINGS_FILE = "settings.json"
# The copy of the settings that the file is written from, in this module's folder of the wired folder.
SETTINGS_COPY_FILE = "written-settings.json"

# HELPERS ---------------------------------------------------------------- #


def _document_source(module: str, brand: str) -> str:
    """Name a module's settings document as the source of an issue."""
    return f"module {module} {WIRING_FOLDER_NAME}/{brand}/{DOCUMENT_FILE_NAME}"


def _copy_path(context) -> str:
    """Give the path of the copy of the written settings inside the wired folder."""
    return f"{context.module}/{SETTINGS_COPY_FILE}"


def loaded_documents(context) -> List[ModuleDocument]:
    """Read the settings document for this brand of every loaded module in load order, leaving out a module that has none."""
    found: List[ModuleDocument] = []
    for module in context.modules:
        document = read_settings_document(document_path(module.folder, WIRING_FOLDER_NAME, context.brand))
        if document is not None:
            found.append((module.name, document))
    return found


def handed_entry(context, settings: dict, replace: List[str], source: str) -> dict:
    """Build the settings entry of one `enforce` group, with each env placeholder filled and each one that cannot be filled reported."""
    problems: List[str] = []
    filled = env_placeholders.fill_envs(settings, context.envs.values, context.envs.is_secret, problems)
    for problem in problems:
        context.issues.add(source, problem)
    return {SETTINGS_KEY: filled, REPLACE_KEY: replace} if replace else {SETTINGS_KEY: filled}


def logged_fingerprint(context, path: str) -> Optional[str]:
    """Give the fingerprint that the previous wiring's log holds for a wired file, or None when it holds none."""
    log = context.writer.previous_log
    for item in log.files if log is not None else []:
        if item.get("path") == path and isinstance(item.get("sha256"), str):
            return item["sha256"]
    return None


def _read_object(path: Path) -> Tuple[Optional[dict], str]:
    """Read a JSON object from a file, giving it or the text that says why there is none."""
    try:
        return read_json_object(path), ""
    except FileNotFoundError:
        return None, "the file was removed"
    except (OSError, ValueError) as error:
        return None, f"the file holds no JSON object: {error}"


def report_outside_changes(context, documents: List[ModuleDocument]) -> None:
    """Compare the settings file on disk with the copy of the settings it was last written from, when the file changed since. Each difference that no `ignore` pattern covers is a wiring issue, and the file is claimed, so that no other report covers it."""
    written, _problem = _read_object(context.writer.wired_folder / _copy_path(context))
    logged = logged_fingerprint(context, SETTINGS_FILE)
    if not documents or written is None or logged is None:
        return
    context.handoffs.hand(OUTSIDE_CHANGES_CLAIM, build_path_claim(SETTINGS_FILE))
    path = context.writer.wired_folder / SETTINGS_FILE
    current, problem = _read_object(path)
    source = f"module {context.module}"
    if current is None:
        context.issues.add(source, f"the settings file {SETTINGS_FILE} was changed outside the wiring ({problem}), and the wiring writes it again")
        return
    if fingerprint(path.read_bytes()) == logged:
        return
    patterns = [pattern for _module, document in documents for group in document.ignore for pattern in group["patterns"]]
    for setting, text in compare.differences(written, current):
        if not compare.is_ignored(setting, patterns):
            context.issues.add(source, f"the setting {setting} was changed outside the wiring ({text}), and the wiring writes the settings again")


def is_settings_entry(value: object) -> bool:
    """Say whether a handed value is a settings entry that the settings file is written from: an object under `settings`, no key but `settings` and `replace`, and a `replace` that is a list of texts with something in them. The settings file leaves out every other value whole, so the copy does too."""
    if not isinstance(value, dict) or not isinstance(value.get(SETTINGS_KEY), dict):
        return False
    if any(key not in ENTRY_KEYS for key in value):
        return False
    replace = value.get(REPLACE_KEY, [])
    return isinstance(replace, list) and all(isinstance(path, str) and path for path in replace)


def handed_settings_entries(context) -> List[Tuple[dict, List[str]]]:
    """Read every settings entry handed so far, as its settings and its dotted paths set whole, leaving out each value that is no entry."""
    return [(value[SETTINGS_KEY], list(value.get(REPLACE_KEY, []))) for value in context.handoffs.get(SETTINGS_HANDOFF) if is_settings_entry(value)]


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_settings_documents(context) -> None:
    """Report the problems of each settings document, hand each valid `enforce` group in load order, then report the settings changed outside the wiring."""
    documents = loaded_documents(context)
    for module, document in documents:
        source = _document_source(module, context.brand)
        for problem in document.problems:
            context.issues.add(source, problem)
        for group in document.enforce:
            context.handoffs.hand(SETTINGS_HANDOFF, handed_entry(context, group["settings"], group["replace"], source))
    report_outside_changes(context, documents)


def write_settings_copy(context) -> None:
    """Keep a copy of the settings merged from every handed entry, the settings that the file is written from, when a settings document applies and an entry is handed."""
    if not loaded_documents(context):
        return
    entries = handed_settings_entries(context)
    if entries:
        context.writer.write(_copy_path(context), render_json_object(merge.merge_entries(entries)))
