"""Merge the settings of a loaded module: its options and feature switches as its `module.json` states them, then what each profile configures, filled from the envs."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import os
from typing import Any, Dict

from baseline.features.issues.issues import Issues, module_text
from baseline.features.modules.declaration import FEATURES_KEY
from baseline.features.profiles.env_filling import LEFT_OUT, EnvFiller
from baseline.features.profiles.envs import ResolvedEnvs
from baseline.features.profiles.loaded_modules import LoadedModule
from baseline.features.profiles.merge import lay_over
from baseline.file_names import MODULE_FILE_NAME

# HELPERS ---------------------------------------------------------------- #


def _known_options(module: LoadedModule, layer: dict, file: str, issues: Issues) -> dict:
    """Give the options of a layer without a feature's group that is no object, reporting it and each option that the module's `options` lack, inside a feature's group too."""
    source, options = module_text(module.folder, module.label), module.declaration.options
    kept: Dict[str, Any] = {}
    for key, value in layer.items():
        if key != FEATURES_KEY and key not in options:
            issues.add(file, f"{source}: the setting {key} is not an option of the module")
        elif key in module.declaration.features and isinstance(options.get(key), dict):
            if not isinstance(value, dict):
                issues.add(file, f"{source}: {key} holds the options of a feature and is not an object, so it is ignored")
                continue
            for name in value:
                if name not in options[key]:
                    issues.add(file, f"{source}: the setting {key}.{name} is not an option of the module")
        kept[key] = value
    return kept


def _usable_layer(module: LoadedModule, layer: dict, file: str, issues: Issues) -> dict:
    """Give a layer of settings without each feature switch that the module does not list or that is not true or false, reporting each."""
    if FEATURES_KEY not in layer:
        return layer
    source = module_text(module.folder, module.label)
    kept = {}
    for name, on in layer[FEATURES_KEY].items():
        if name not in module.declaration.features:
            issues.add(file, f"{source}: {name} is not a feature of the module")
        elif not isinstance(on, bool):
            issues.add(file, f"{source}: the feature {name} is not true or false, so it is ignored")
        else:
            kept[name] = on
    return {**{key: value for key, value in layer.items() if key != FEATURES_KEY}, **({FEATURES_KEY: kept} if kept else {})}


# CORE - SETTINGS ---------------------------------------------------------------- #


def resolve_settings(module: LoadedModule, envs: ResolvedEnvs, issues: Issues) -> None:
    """Merge a module's settings in place: its options and features as its `module.json` states them, then what each file configures for its folder, in the order the files apply, filled from the envs."""
    defaults_file = os.path.join(module.folder, MODULE_FILE_NAME)
    lay_over(module.settings, module.setting_sources, module.declaration.default_settings, defaults_file)
    for file, stated in module.entry.option_layers:
        layer = EnvFiller(envs, file, issues).fill(stated, module_text(module.folder, module.label), module.settings)
        if layer is not LEFT_OUT:
            layer = _usable_layer(module, _known_options(module, layer, file, issues), file, issues)
            lay_over(module.settings, module.setting_sources, layer, file)
