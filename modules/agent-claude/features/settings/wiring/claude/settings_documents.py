"""The settings documents: `content/settings/<brand>.json` of each loaded module, whose `enforce` groups are handed to Claude's settings file in load order, after the entries of every module, followed by the model that the option `model` names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Tuple

from baseline.features.placeholders.placeholders import ENV_PATTERN
from lib.forms.handed import is_text
from lib.forms.settings_document import DOCUMENT_PATH, REPLACE_KEY, SETTINGS_KEY, SettingsDocument, read_settings_document
from lib.options.settings_file import OptionCheck, read_options

from .settings_file import SETTINGS_HANDOFF

# CONSTANTS ---------------------------------------------------------------- #

MODEL_OPTION = "model"
MODEL_KEY = "model"
OPTION_CHECKS = {MODEL_OPTION: OptionCheck(lambda value: value is None or is_text(value), "a model name or null")}

# HELPERS ---------------------------------------------------------------- #


def fill_envs(value: Any, envs, problems: List[str]) -> Any:
    """Give a copy of a settings value with each `{{ENV:<name>}}` of its texts filled, keys included, at any depth. One that cannot be filled stays as written, with a problem."""

    def fill(match) -> str:
        """Give the value of one env."""
        name = match.group(1)
        if name in envs.values:
            return envs.values[name]
        problems.append(f"the env {name} is a secret, whose value never goes into a settings file, so its placeholder stays" if envs.is_secret(name) else f"the env {name} is not set, so its placeholder stays")
        return match.group(0)

    if isinstance(value, str):
        return ENV_PATTERN.sub(fill, value)
    if isinstance(value, dict):
        return {fill_envs(key, envs, problems): fill_envs(item, envs, problems) for key, item in value.items()}
    if isinstance(value, list):
        return [fill_envs(item, envs, problems) for item in value]
    return value


# CORE - SETTINGS DOCUMENTS ---------------------------------------------------------------- #


def loaded_documents(context) -> List[Tuple[str, SettingsDocument]]:
    """Read the settings document of every loaded module for this brand, in load order, each with the source that names it in an issue."""
    path = DOCUMENT_PATH.format(brand=context.brand)
    return [(f"{context.issues.module_source(module.key)} {path}", read_settings_document(Path(module.folder, path))) for module in context.modules]


def enforced_settings(context) -> List[Any]:
    """Give the settings of every `enforce` group as it will be handed, without reporting its problems."""
    return [fill_envs(group[SETTINGS_KEY], context.envs, []) for _source, document in loaded_documents(context) for group in document.enforce]


def hand_settings_documents(context) -> None:
    """Hand each valid `enforce` group as a settings entry, and report each problem of a document."""
    for source, document in loaded_documents(context):
        problems = list(document.problems)
        for group in document.enforce:
            settings = fill_envs(group[SETTINGS_KEY], context.envs, problems)
            context.handoffs.hand(SETTINGS_HANDOFF, {SETTINGS_KEY: settings, REPLACE_KEY: group.get(REPLACE_KEY, [])})
        for problem in problems:
            context.issues.add(source, problem)


def hand_model(context) -> None:
    """Hand the settings entry of the option `model` when it is set."""
    model = read_options(context, OPTION_CHECKS)[MODEL_OPTION]
    if model is not None:
        context.handoffs.hand(SETTINGS_HANDOFF, {SETTINGS_KEY: {MODEL_KEY: model}})
