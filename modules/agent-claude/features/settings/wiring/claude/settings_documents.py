"""The settings documents: `content/settings/<brand>.json` of each loaded module, whose `enforce` groups are handed to Claude's settings file in load order, after the entries of every module, followed by the model that the option `settings.model` names."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Tuple

from baseline.features.placeholders.placeholders import ENV_PATTERN, env_in_text
from lib.forms.handed import is_text
from lib.forms.settings_document import DOCUMENT_PATH, REPLACE_KEY, SETTINGS_KEY, SettingsDocument, read_settings_document
from lib.options.settings_file import OptionCheck, read_options

from .permission_paths import with_permission_paths
from .settings_file import SETTINGS_HANDOFF

# CONSTANTS ---------------------------------------------------------------- #

OPTION_GROUP = "settings"
MODEL_OPTION = "model"
MODEL_KEY = "model"
OPTION_CHECKS = {MODEL_OPTION: OptionCheck(lambda value: value is None or is_text(value), "a model name or null")}

# HELPERS ---------------------------------------------------------------- #


def fill_envs(value: Any, envs, problems: List[str]) -> Any:
    """Give a copy of a settings value with each `{{ENV:<name>}}` of its texts filled, keys included, at any depth, as in any text that an agent reads. A secret stays as written."""

    def fill(match) -> str:
        """Give what one placeholder becomes."""
        text, found = env_in_text(match.group(1), envs)
        problems.extend(found)
        return match.group(0) if text is None else text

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


def filled_settings(group: dict, envs, problems: List[str]) -> Any:
    """Give the settings of an `enforce` group as they are handed: with each env filled, and each path of a permission rule in the form that the agent matches."""
    return with_permission_paths(fill_envs(group[SETTINGS_KEY], envs, problems))


def enforced_settings(context) -> List[Any]:
    """Give the settings of every `enforce` group as it will be handed, without reporting its problems."""
    return [filled_settings(group, context.envs, []) for _source, document in loaded_documents(context) for group in document.enforce]


def hand_settings_documents(context) -> None:
    """Hand each valid `enforce` group as a settings entry, and report each problem of a document."""
    for source, document in loaded_documents(context):
        problems = list(document.problems)
        for group in document.enforce:
            settings = filled_settings(group, context.envs, problems)
            context.handoffs.hand(SETTINGS_HANDOFF, {SETTINGS_KEY: settings, REPLACE_KEY: group.get(REPLACE_KEY, [])})
        for problem in problems:
            context.issues.add(source, problem)


def hand_model(context) -> None:
    """Hand the settings entry of the option `settings.model` when it is set."""
    model = read_options(context, OPTION_CHECKS, group=OPTION_GROUP)[MODEL_OPTION]
    if model is not None:
        context.handoffs.hand(SETTINGS_HANDOFF, {SETTINGS_KEY: {MODEL_KEY: model}})
