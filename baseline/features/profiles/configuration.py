"""Lay the configuration of a profile over the modules it names: whether each is on, and its feature switches and options, which are kept as stated until the module is read."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import Any

from baseline.features.modules.declaration import FEATURES_KEY
from baseline.features.profiles.env_filling import LEFT_OUT, EnvFiller
from baseline.features.profiles.load_order import FIELD_ENABLED, LoadOrder, LoadOrderEntry
from baseline.features.profiles.profile_file import ProfileFile
from baseline.file_names import PROFILE_CONFIGURATION_KEY
from lib.names.names import real_path

# CONSTANTS ---------------------------------------------------------------- #

FIELD_OPTIONS = "options"

# The fields of a module's configuration, which mirror those of a `module.json`.
CONFIGURATION_FIELDS = (FIELD_ENABLED, FEATURES_KEY, FIELD_OPTIONS)

# HELPERS ---------------------------------------------------------------- #


def _object_field(stated: dict, key: str, place: str, filler: EnvFiller) -> dict:
    """Read a field that must be an object: an empty one when it is missing or not an object (the last is reported)."""
    value = stated.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        filler.issues.add(filler.file, f"{place}.{key} is not an object, so it is ignored")
        return {}
    return value


def _lay_over_enabled(entry: LoadOrderEntry, stated: Any, place: str, filler: EnvFiller) -> None:
    """Turn a module on or off when the profile states it, reporting a value that is not true or false."""
    if stated is None:
        return
    enabled = filler.fill(stated, f"{place}.{FIELD_ENABLED}", entry.enabled)
    if isinstance(enabled, bool):
        entry.enabled = enabled
        entry.sources[FIELD_ENABLED] = filler.file
    elif enabled is not LEFT_OUT:
        filler.issues.add(filler.file, f"{place}.{FIELD_ENABLED} is not true or false, so it is ignored")


def _usable_fields(entry: LoadOrderEntry, stated: dict, place: str, filler: EnvFiller) -> dict:
    """Give the fields of a module's configuration without each unknown one, reporting it. The baseline takes options only."""
    allowed = (FIELD_OPTIONS,) if entry.is_baseline else CONFIGURATION_FIELDS
    for key in stated:
        if key not in CONFIGURATION_FIELDS:
            filler.issues.add(filler.file, f"{place}.{key} is not a field of a module's configuration, so it is ignored")
        elif key not in allowed:
            filler.issues.add(filler.file, f"{place}.{key} is ignored: the baseline is always on with fixed {FEATURES_KEY}, and takes {FIELD_OPTIONS} only")
    return {key: value for key, value in stated.items() if key in allowed}


# CORE - CONFIGURATION ---------------------------------------------------------------- #


def lay_over_configuration(state: LoadOrder, profile: ProfileFile, filler: EnvFiller) -> None:
    """Lay what a profile configures over the entry of each folder that its names reach, in place."""
    for name, stated in profile.configuration.items():
        place = f"{PROFILE_CONFIGURATION_KEY}.{name}"
        if name not in state.names:
            filler.issues.add(profile.file, f"{place}: {name} is not the name of a module, so it is ignored")
            continue
        if state.names[name] is None or stated is None:
            continue
        if not isinstance(stated, dict):
            filler.issues.add(profile.file, f"{place} is not an object, so it is ignored")
            continue
        entry = state.entries[real_path(state.names[name])]
        fields = _usable_fields(entry, stated, place, filler)
        _lay_over_enabled(entry, fields.get(FIELD_ENABLED), place, filler)
        options = dict(_object_field(fields, FIELD_OPTIONS, place, filler))
        if FEATURES_KEY in options:
            filler.issues.add(profile.file, f"{place}.{FIELD_OPTIONS}: {FEATURES_KEY} is no option: state it beside {FIELD_OPTIONS}")
            del options[FEATURES_KEY]
        features = _object_field(fields, FEATURES_KEY, place, filler)
        layer = {**options, **({FEATURES_KEY: features} if features else {})}
        if layer:
            entry.option_layers.append((profile.file, layer))
