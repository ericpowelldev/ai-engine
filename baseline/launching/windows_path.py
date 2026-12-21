"""The user's own Path value on Windows, read and changed through a runner of one PowerShell command."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import subprocess
from typing import Callable, Optional, Set, Tuple

# TYPES ---------------------------------------------------------------- #

# Runs one PowerShell command and gives its output.
PowerShellRunner = Callable[[str], str]

# CONSTANTS ---------------------------------------------------------------- #

# Prints three lines: the kind of the user's Path value (Missing when there is none), the value as stored with its %...% references, and the value with them expanded.
READ_USER_PATH = (
    "$key = Get-Item -LiteralPath 'HKCU:\\Environment'; "
    "$raw = $key.GetValue('Path', $null, 'DoNotExpandEnvironmentNames'); "
    "if ($null -eq $raw) { 'Missing'; ''; '' } "
    "else { $key.GetValueKind('Path').ToString(); $raw; "
    "[Environment]::ExpandEnvironmentVariables($raw) }"
)
MISSING_KIND = "Missing"
NEW_KIND = "ExpandString"

# A user variable that is set and removed only to send the settings-change broadcast, so that windows opened later see the new Path.
BROADCAST_VARIABLE = "ENGINE_PATH_REFRESH"

# The outcomes of adding an entry
ADDED = "added"
NAMED = "named"
REFUSED = "refused"

# VARIABLES ---------------------------------------------------------------- #

kept_kinds = ("String", "ExpandString")

# HELPERS ---------------------------------------------------------------- #


def comparable_entry(entry: str) -> str:
    """Reduce an entry of the Path to the form that two entries are compared in."""
    return entry.strip().replace("/", "\\").rstrip("\\").lower()


def windows_form(folder: str) -> str:
    """Write a folder with backslashes and no trailing one."""
    return folder.replace("/", "\\").rstrip("\\")


def output_lines(output: str, count: int) -> list:
    """Split a runner's output into exactly `count` lines, without a byte order mark, padding with empty lines."""
    lines = output.lstrip("\ufeff").replace("\r\n", "\n").split("\n")
    return (lines + [""] * count)[:count]


def read_user_path(run: PowerShellRunner) -> Tuple[Optional[str], str, str]:
    """Read the kind (None when the value is missing), the stored value, and the expanded value of the user's Path."""
    kind, stored, expanded = output_lines(run(READ_USER_PATH), 3)
    return (None if kind == MISSING_KIND else kind), stored, expanded


def broadcast_script() -> str:
    """Build the commands that send the settings-change broadcast."""
    return (
        "[Environment]::SetEnvironmentVariable('%s', '1', 'User'); "
        "[Environment]::SetEnvironmentVariable('%s', $null, 'User')" % (BROADCAST_VARIABLE, BROADCAST_VARIABLE)
    )


def write_script(value: str, kind: str) -> str:
    """Build the command that stores the user's Path with a kind, then broadcasts."""
    return (
        "$key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true); "
        "$key.SetValue('Path', %s, [Microsoft.Win32.RegistryValueKind]::%s); $key.Close(); %s"
        % (powershell_literal(value), kind, broadcast_script())
    )


def delete_script() -> str:
    """Build the command that deletes the user's Path value, then broadcasts."""
    return (
        "$key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true); "
        "$key.DeleteValue('Path', $false); $key.Close(); %s" % broadcast_script()
    )


def named_entries(stored: str, expanded: str) -> Set[str]:
    """Collect the comparable entries of the Path, as stored and as expanded."""
    return {comparable_entry(item) for item in stored.split(";") + expanded.split(";") if item.strip()}


# CORE - WINDOWS PATH ENTRY ---------------------------------------------------------------- #


def run_powershell(script: str) -> str:
    """Run one PowerShell command on this machine and return its output without the last line ending."""
    command = "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; " + script
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        capture_output=True,
        check=True,
    )
    return result.stdout.decode("utf-8", errors="replace").rstrip("\r\n")


def powershell_literal(text: str) -> str:
    """Write a PowerShell string in single quotes, which expands nothing."""
    return "'%s'" % text.replace("'", "''")


def add_entry(folder: str, run: PowerShellRunner) -> Tuple[str, str]:
    """Append the folder to the user's Path, keeping the value's kind and its %...% references. Return `ADDED`, `NAMED`, or `REFUSED` with the entry or the line that says why."""
    entry = windows_form(folder)
    kind, stored, expanded = read_user_path(run)
    if comparable_entry(entry) in named_entries(stored, expanded):
        return NAMED, entry
    if kind is not None and kind not in kept_kinds:
        return REFUSED, "the user Path value has the kind %s, so %s was not added to it" % (kind, entry)
    kept = stored.rstrip(";")
    run(write_script(kept + ";" + entry if kept else entry, kind or NEW_KIND))
    return ADDED, entry


def remove_entry(entry: str, run: PowerShellRunner) -> bool:
    """Remove each stored entry of the user's Path that is the entry, keep the rest and the kind, and delete a value that is left empty. Return whether the value changed."""
    kind, stored, _ = read_user_path(run)
    if kind not in kept_kinds:
        return False
    target = comparable_entry(entry)
    items = stored.split(";")
    left = [item for item in items if not (item.strip() and comparable_entry(item) == target)]
    if len(left) == len(items):
        return False
    value = ";".join(left)
    run(write_script(value, kind) if value.strip(";") else delete_script())
    return True
