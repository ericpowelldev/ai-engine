"""Merge settings layers: each layer is laid over the ones before it, and the source of each value is kept."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from typing import Any, Dict

from lib.options.options_table import option_rows

# HELPERS ---------------------------------------------------------------- #


def is_empty_value(value: Any) -> bool:
    """Tell whether a value never replaces another: `null`, an empty text, or an empty object. An empty list is a value."""
    return value is None or value == "" or value == {}


def leaf_paths(value: Any, path: str) -> list:
    """List the dotted paths of the leaves of a value: a non-empty object is split, anything else is one leaf."""
    if isinstance(value, dict) and value:
        return [f"{path}.{name}" if path else name for name, _ in option_rows(value)]
    return [path]


def _forget_sources(sources: Dict[str, str], path: str) -> None:
    """Drop the sources recorded at a path and below it."""
    for leaf in [leaf for leaf in sources if leaf == path or leaf.startswith(path + ".")]:
        del sources[leaf]


# CORE - LAYERING ---------------------------------------------------------------- #


def lay_over(
    base: Dict[str, Any], sources: Dict[str, str], layer: Dict[str, Any], source: str, path: str = ""
) -> None:
    """Lay a layer over base in place: objects join key by key, a list (an empty one too) or other value replaces, and `null`, empty text, or an empty object never replaces."""
    for key, item in layer.items():
        here = f"{path}.{key}" if path else key
        if key in base and is_empty_value(item):
            continue
        if isinstance(item, dict) and item and isinstance(base.get(key), dict):
            lay_over(base[key], sources, item, source, here)
            continue
        _forget_sources(sources, here)
        base[key] = copy.deepcopy(item)
        for leaf in leaf_paths(item, here):
            sources[leaf] = source
