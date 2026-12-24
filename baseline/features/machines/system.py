"""What this machine runs on, as its machine file states it: the operating system, the major version of it, and the type of the processor."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import platform
import re
from pathlib import Path
from typing import Dict

from baseline.features.launching.machine import LINUX, MAC, WINDOWS
from baseline.features.machines.machine_files import SYSTEM_OS_FIELD, SYSTEM_OS_VERSION_FIELD, SYSTEM_PROCESSOR_FIELD

# CONSTANTS ---------------------------------------------------------------- #

# Windows 11 goes on with the version number of Windows 10, and only its builds, from this one on, tell the two apart.
FIRST_WINDOWS_11_BUILD = 22000

ARM64 = "arm64"
X64 = "x64"

# What the version of the kernel holds on a Mac with such a processor
MAC_ARM64_KERNEL = "RELEASE_ARM64"

LINUX_RELEASE_FILE = Path("/etc/os-release")

# VARIABLES ---------------------------------------------------------------- #

processor_types = {"aarch64": ARM64, "amd64": X64, "arm64": ARM64, "x86_64": X64}

# HELPERS ---------------------------------------------------------------- #


def _release_text() -> str:
    """Read the file that names a Linux distribution, or give an empty text."""
    try:
        return LINUX_RELEASE_FILE.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


# CORE - SYSTEM ---------------------------------------------------------------- #


def windows_version(release: str, version: str) -> str:
    """Give the major version of Windows from its release and its version, whose last part is the build."""
    build = version.rsplit(".", 1)[-1]
    return "11" if release == "10" and build.isdigit() and int(build) >= FIRST_WINDOWS_11_BUILD else release.split(".", 1)[0]


def linux_version(release_text: str) -> str:
    """Give the distribution and its major version, such as `debian 12`, from the text of the file that names them."""
    stated = dict(re.findall(r"^(ID|VERSION_ID)=[\"']?([^\"'\n]*)", release_text, re.MULTILINE))
    major = stated.get("VERSION_ID", "").split(".", 1)[0]
    return f"{stated.get('ID', '')} {major}".strip()


def processor_type(machine: str, kernel: str) -> str:
    """Give the type of the processor. A program that a Mac translates sees another type than the kernel names."""
    return ARM64 if MAC_ARM64_KERNEL in kernel else processor_types.get(machine.lower(), machine.lower())


def system_of_machine(platform_name: str) -> Dict[str, str]:
    """Give each fact of this machine's system by its field of the machine file, without one that is not known."""
    versions = {
        LINUX: lambda: linux_version(_release_text()),
        MAC: lambda: platform.mac_ver()[0].split(".", 1)[0],
        WINDOWS: lambda: windows_version(platform.release(), platform.version()),
    }
    facts = {
        SYSTEM_OS_FIELD: platform_name,
        SYSTEM_OS_VERSION_FIELD: versions[platform_name](),
        SYSTEM_PROCESSOR_FIELD: processor_type(platform.machine(), platform.version()),
    }
    return {field: fact for field, fact in facts.items() if fact}
