"""Running a script file as the main program inside this process, with the caller's state given back when it ends."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import os
import sys
from types import ModuleType
from typing import Iterator, Mapping, Optional, Sequence

from baseline.features.modules.module_code import package_of
from lib.names.names import is_inside

# CONSTANTS ---------------------------------------------------------------- #

MAIN_MODULE_NAME = "__main__"

# The part of an exit code that a system other than Windows keeps.
EXIT_CODE_MASK = 0xFF

# HELPERS ---------------------------------------------------------------- #


def _exit_code_of(value: object) -> int:
    """Give the exit code of a value passed to `sys.exit`, as a process ends with it: None is 0, a number is itself, and anything else is printed on stderr and is 1."""
    if value is None:
        return 0
    if isinstance(value, int):
        return int(value) if os.name == "nt" else value & EXIT_CODE_MASK
    print(value, file=sys.stderr)
    return 1


def _main_module(script_path: str) -> ModuleType:
    """Give the empty main module of a script, whose package lets the script import its module's code by relative imports."""
    module = ModuleType(MAIN_MODULE_NAME)
    module.__file__ = script_path
    module.__package__ = package_of(script_path)
    return module


def _set_environment(environment: Mapping[str, str]) -> None:
    """Make the process's environment the one given, changing only the variables that differ."""
    for name in [name for name in os.environ if name not in environment]:
        del os.environ[name]
    for name, value in environment.items():
        if os.environ.get(name) != value:
            os.environ[name] = value


@contextlib.contextmanager
def _script_state(main_module: ModuleType, script_path: str, arguments: Sequence[str], environment: Mapping[str, str], engine_root: str, cwd: Optional[str]) -> Iterator[None]:
    """Give the process the state that a Python started on the script has, and put the caller's back after: the main module, the arguments, the import path (the script's real folder, then the engine's root), the environment, and the current folder when one is given. A script outside the engine's folder writes no bytecode beside itself. The streams are the caller's own."""
    saved = (sys.modules[MAIN_MODULE_NAME], sys.argv, sys.path, sys.dont_write_bytecode, dict(os.environ), sys.stdin, sys.stdout, sys.stderr)
    folder = os.getcwd() if cwd else None
    try:
        sys.modules[MAIN_MODULE_NAME] = main_module
        sys.argv = [script_path, *arguments]
        sys.path = [os.path.dirname(os.path.realpath(script_path)), engine_root, *(place for place in sys.path if place != engine_root)]
        sys.dont_write_bytecode = sys.dont_write_bytecode or not is_inside(script_path, engine_root)
        _set_environment(environment)
        if cwd:
            os.chdir(cwd)
        yield
    finally:
        sys.modules[MAIN_MODULE_NAME], sys.argv, sys.path, sys.dont_write_bytecode, environ, sys.stdin, sys.stdout, sys.stderr = saved
        _set_environment(environ)
        if folder:
            os.chdir(folder)


# CORE - SCRIPT PROCESS ---------------------------------------------------------------- #


def run_script_file(script_path: str, arguments: Sequence[str], environment: Mapping[str, str], engine_root: str, cwd: Optional[str] = None) -> int:
    """Run a script of a module as the main program and give its exit code. An uncaught exception is printed as Python prints it and gives 1, and an interrupt goes on to the caller."""
    main_module = _main_module(script_path)
    with _script_state(main_module, script_path, arguments, environment, engine_root, cwd):
        try:
            with open(script_path, "rb") as file:
                code = compile(file.read(), script_path, "exec", dont_inherit=True)
            exec(code, main_module.__dict__)
        except SystemExit as exit_request:
            return _exit_code_of(exit_request.code)
        except Exception as error:
            traceback = error.__traceback__.tb_next if error.__traceback__ else None
            sys.excepthook(type(error), error.with_traceback(traceback), traceback)
            return 1
    return 0
