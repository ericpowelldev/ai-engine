"""The paths of Claude's permission rules: Claude compares a rule with a path in its POSIX form, so a folder with a drive, `D:\\work`, is written as `//d/work`."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import re
from typing import Any

# CONSTANTS ---------------------------------------------------------------- #

PERMISSIONS_KEY = "permissions"
RULE_LISTS = ("allow", "ask", "deny")

DRIVE_PATH_PATTERN = re.compile(r"([A-Za-z]):(?:[\\/](.*))?", re.DOTALL)

# A rule of a tool that takes a path, whose path starts with a drive, after any slashes that mark it as absolute.
DRIVE_RULE_PATTERN = re.compile(r"(Read|Edit)\(/*([A-Za-z]:[\\/].*)\)", re.DOTALL)

# CORE - PERMISSION PATHS ---------------------------------------------------------------- #


def permission_path(path: str) -> str:
    """Give an absolute path in the form that a rule states it, without the slash that marks it as absolute: a drive becomes the first folder, and any other path stays as it is."""
    found = DRIVE_PATH_PATTERN.fullmatch(path)
    if found is None:
        return path
    rest = (found.group(2) or "").replace("\\", "/")
    return f"/{found.group(1).lower()}/{rest}".rstrip("/")


def permission_rule(rule: Any) -> Any:
    """Give a permission rule with a path on a drive in the form that Claude matches, and every other value as it is."""
    found = DRIVE_RULE_PATTERN.fullmatch(rule) if isinstance(rule, str) else None
    return f"{found.group(1)}(/{permission_path(found.group(2))})" if found else rule


def with_permission_paths(settings: Any) -> Any:
    """Give settings with the rules of each permission list in the form that Claude matches."""
    permissions = settings.get(PERMISSIONS_KEY) if isinstance(settings, dict) else None
    if not isinstance(permissions, dict):
        return settings
    lists = {name: [permission_rule(rule) for rule in rules] for name, rules in permissions.items() if name in RULE_LISTS and isinstance(rules, list)}
    return {**settings, PERMISSIONS_KEY: {**permissions, **lists}}
