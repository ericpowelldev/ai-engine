"""The agent settings documents for Claude: the hand connector reads `wiring/claude/settings.json` of every loaded module in load order, hands each `enforce` group to Claude's settings file, and reports the settings changed outside the wiring by comparing the file with the copy that the agent module writes."""

# IMPORTS ---------------------------------------------------------------- #

from pathlib import Path
from typing import List, Optional, Tuple

from baseline.connectors.wiring_load import WIRING_FOLDER_NAME
from baseline.wired_folder.log import fingerprint
from lib.files.files import read_json_object
from lib.forms.outside_changes_claim import OUTSIDE_CHANGES_CLAIM, build_path_claim
from lib.forms.handed import is_text
from lib.forms.settings_document import DOCUMENT_FILE_NAME, SETTINGS_KEY, SettingsDocument, document_path, read_settings_document
from lib.options.settings_file import OptionCheck, check_options

from ..shared import compare, env_placeholders

# TYPES ---------------------------------------------------------------- #

# A loaded module's agent settings document: the module's key and the document.
ModuleDocument = Tuple[str, SettingsDocument]

# CONSTANTS ---------------------------------------------------------------- #

# The handoff that the settings file of Claude's wiring reads, in the form `{"settings": <object>, "replace": [<dotted path>, ...]}`.
SETTINGS_HANDOFF = "claude_settings"
REPLACE_KEY = "replace"

# The settings file that Claude's wiring writes in the wired folder.
SETTINGS_FILE = "settings.json"
# The copy that the brand's agent module writes beside the settings file.
SETTINGS_COPY_FILE = "written-settings.json"

# The settings key and the option that sets it.
MODEL_KEY = "model"
MODEL_OPTION = "model"
# The option checked by `check_options`: absent (null), or the name of a model.
OPTION_CHECKS = {MODEL_OPTION: OptionCheck(lambda value: value is None or is_text(value), "a model name or null")}

# HELPERS ---------------------------------------------------------------- #


def model_entry(model: Optional[str]) -> Optional[dict]:
    """Build the settings entry that sets the model, or None when the option is absent."""
    return {SETTINGS_KEY: {MODEL_KEY: model}} if model is not None else None


def _document_source(issues, module: str, brand: str) -> str:
    """Name a module's agent settings document as the source of an issue."""
    return f"{issues.module_source(module)} {WIRING_FOLDER_NAME}/{brand}/{DOCUMENT_FILE_NAME}"


def loaded_documents(context) -> List[ModuleDocument]:
    """Read the agent settings document for this brand of every loaded module in load order, leaving out a module that has none."""
    found: List[ModuleDocument] = []
    for module in context.modules:
        document = read_settings_document(document_path(module.folder, WIRING_FOLDER_NAME, context.brand))
        if document is not None:
            found.append((module.key, document))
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
    written, _problem = _read_object(context.writer.wired_folder / SETTINGS_COPY_FILE)
    logged = logged_fingerprint(context, SETTINGS_FILE)
    if not documents or written is None or logged is None:
        return
    context.handoffs.hand(OUTSIDE_CHANGES_CLAIM, build_path_claim(SETTINGS_FILE))
    path = context.writer.wired_folder / SETTINGS_FILE
    current, problem = _read_object(path)
    source = context.issues.module_source(context.module_key)
    if current is None:
        context.issues.add(source, f"the settings file {SETTINGS_FILE} was changed outside the wiring ({problem}), and the wiring writes it again")
        return
    if fingerprint(path.read_bytes()) == logged:
        return
    patterns = [pattern for _module, document in documents for group in document.ignore for pattern in group["patterns"]]
    for setting, text in compare.differences(written, current):
        if not compare.is_ignored(setting, patterns):
            context.issues.add(source, f"the setting {setting} was changed outside the wiring ({text}), and the wiring writes the settings again")


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def hand_model(context) -> None:
    """Hand the settings entry of the option `model` when it is set, after the entries of the documents so that it wins. An option of the wrong form takes its default, with a wiring issue."""
    checked = check_options(context.options, OPTION_CHECKS, context.option_defaults)
    source = context.issues.module_source(context.module_key)
    for problem in checked.problems:
        context.issues.add(source, problem)
    entry = model_entry(checked.values[MODEL_OPTION])
    if entry is not None:
        context.handoffs.hand(SETTINGS_HANDOFF, entry)


def hand_settings_documents(context) -> None:
    """Report the problems of each agent settings document, hand each valid `enforce` group in load order, then report the settings changed outside the wiring."""
    documents = loaded_documents(context)
    for module, document in documents:
        source = _document_source(context.issues, module, context.brand)
        for problem in document.problems:
            context.issues.add(source, problem)
        for group in document.enforce:
            context.handoffs.hand(SETTINGS_HANDOFF, handed_entry(context, group["settings"], group["replace"], source))
    hand_model(context)
    report_outside_changes(context, documents)
