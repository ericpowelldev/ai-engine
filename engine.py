#!/usr/bin/env python3
"""engine.py: the engine's one entry script. It refuses a Python older than the engine's minimum, then runs one of the engine's scripts by its word with the arguments after the word.

Usage: engine.py <word> [arguments...]
Words: setup, wire, unwire, launch, create-profile, create-launchers, sync-engine, create-module, register, desktop, load-order, run (a module's script).
"""

# This file must parse on any Python, so that an old one reaches the version check: it holds no syntax newer than Python 2.7, such as f-strings, annotations, or print with a file argument.

# IMPORTS ---------------------------------------------------------------- #

import importlib
import os
import runpy
import sys

# CONSTANTS ---------------------------------------------------------------- #

# The engine's root: the folder of this file as it was started, with links kept, so that an engine root made of links stays that root.
ENGINE_ROOT = os.path.dirname(os.path.abspath(__file__))

# The file that states the oldest Python that runs the engine, read by its path, since the engine's packages need Python 3.3 or newer to import.
PYTHON_VERSION_FILE = os.path.join(ENGINE_ROOT, "baseline", "features", "entry", "python_version.py")

# Each word that the entry script knows, in the order the list prints them.
SCRIPT_WORDS = ("setup", "wire", "unwire", "launch", "create-profile", "create-launchers", "sync-engine", "create-module", "register", "desktop", "load-order", "run")

# HELPERS ---------------------------------------------------------------- #


def minimum_python_version():
    """Read the oldest Python version that runs the engine."""
    return tuple(runpy.run_path(PYTHON_VERSION_FILE)["MINIMUM_PYTHON_VERSION"])


def python_refusal(version, minimum):
    """Give the line that refuses a Python older than the minimum, or None when the Python is new enough."""
    if tuple(version[:len(minimum)]) >= tuple(minimum):
        return None
    given = ".".join(str(part) for part in version[:3])
    wanted = ".".join(str(part) for part in minimum)
    return "engine.py: this is Python %s, and the engine needs Python %s or newer" % (given, wanted)


def usage_lines():
    """Give the lines that name the entry script's usage and each of its words."""
    return ["usage: engine.py <word> [arguments...]", "words:"] + ["  " + word for word in SCRIPT_WORDS]


def run_script(word, arguments):
    """Run the script of a known word with its arguments, and give its exit code."""
    from baseline.file_names import SCRIPTS_PACKAGE

    script = importlib.import_module(SCRIPTS_PACKAGE + "." + word.replace("-", "_"))
    return script.main(list(arguments))


# CORE - ORCHESTRATORS ---------------------------------------------------------------- #


def main(argv, version=None):
    """Refuse an old Python, put the engine's root first on the import path, then run the script of the word given and give its exit code."""
    refusal = python_refusal(sys.version_info if version is None else version, minimum_python_version())
    if refusal is not None:
        sys.exit(refusal)
    if sys.path[:1] != [ENGINE_ROOT]:
        sys.path.insert(0, ENGINE_ROOT)

    # The engine's own code is imported only once the Python is known to read it.
    from baseline.features.entry.script_output import START_FAILURE_EXIT_CODE
    from lib.runs.text_streams import use_stream_encoding

    use_stream_encoding()

    if not argv or argv[0] not in SCRIPT_WORDS:
        if argv:
            sys.stderr.write("engine.py: no script has the word %r\n" % argv[0])
        sys.stderr.write("\n".join(usage_lines()) + "\n")
        return START_FAILURE_EXIT_CODE
    return run_script(argv[0], argv[1:])


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
