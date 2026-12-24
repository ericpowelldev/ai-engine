"""The machine file of this machine: found by its host name, picked by its name, or made new."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

from typing import List, Tuple

from baseline.features.entry.script_output import say
from baseline.features.machines.machine_files import (
    DESCRIPTION_FIELD,
    HOST_FIELD,
    MachineFile,
    machine_of_host,
    new_machine_file,
    read_machine_files,
)
from baseline.features.setup.setup_run import SCRIPT_NAME, SetupRun, SetupStopped
from baseline.file_names import MACHINES_FOLDER_NAME
from lib.names.names import path_words

# HELPERS ---------------------------------------------------------------- #


def _short_name(host: str) -> str:
    """Give a host name up to its first dot, as a machine file states it."""
    return host.split(".", 1)[0]


def _new_file(run: SetupRun, name: str, host: str) -> MachineFile:
    """Give a new machine file in memory, or stop at a name that cannot be used."""
    try:
        return new_machine_file(run.process_folder, name, _short_name(host))
    except ValueError as error:
        raise SetupStopped(str(error)) from error


def _asked_new_file(run: SetupRun, host: str) -> MachineFile:
    """Ask for the name of a new machine until one can be used, its host name being the default."""
    default = path_words(_short_name(host))
    while True:
        name = run.questions.ask_text(f"Name of this machine, for its file in {MACHINES_FOLDER_NAME}/" + (f" [{default}]: " if default else ": ")) or default
        try:
            return _new_file(run, name, host)
        except SetupStopped as problem:
            print(problem)


def _with_host(machine: MachineFile, host: str) -> MachineFile:
    """Give a machine file with this machine's host name, which a name that already matches keeps as it is."""
    if host and machine_of_host([machine], host) is None:
        machine.data[HOST_FIELD] = _short_name(host)
    return machine


def _picked_by_name(run: SetupRun, files: List[MachineFile], name: str, host: str) -> Tuple[MachineFile, bool]:
    """Give the machine file of a name, or a new one."""
    found = next((machine for machine in files if machine.name == name), None)
    return (_new_file(run, name, host), True) if found is None else (_with_host(found, host), False)


def _picked_by_person(run: SetupRun, files: List[MachineFile], host: str) -> Tuple[MachineFile, bool]:
    """Ask which machine this is, or give a new file. Without a terminal, stop with the choices."""
    if not run.questions.interactive:
        names = ", ".join(machine.name for machine in files) or "none that can be read"
        raise SetupStopped(f"no file in {MACHINES_FOLDER_NAME}/ has the host name {host!r} of this machine: run it again with --machine <name>, one of the files there ({names}) or a new name")
    print(f"No file in {MACHINES_FOLDER_NAME}/ has the host name {host!r} of this machine. Which machine is it?")
    described = [": ".join(part for part in (machine.name, str(machine.data.get(DESCRIPTION_FIELD) or "")) if part) for machine in files]
    chosen = run.questions.ask_choice([*described, "a new one"])
    if chosen is None or chosen == len(files):
        return _asked_new_file(run, host), True
    return _with_host(files[chosen], host), False


def _first_file(run: SetupRun, host: str) -> MachineFile:
    """Give the first machine file of a process folder, named from the host, or from the person's answer."""
    if run.questions.interactive:
        return _asked_new_file(run, host)
    name = path_words(_short_name(host))
    if not name:
        raise SetupStopped("this machine has no host name to name its file by: run it again with --machine <name>")
    return _new_file(run, name, host)


# CORE - THIS MACHINE ---------------------------------------------------------------- #


def file_of_this_machine(run: SetupRun, host: str, chosen: str) -> Tuple[MachineFile, bool]:
    """Give this machine's file, in memory only, and whether it is new. A chosen name wins over the host name."""
    files, problems = read_machine_files(run.process_folder)
    for problem in problems:
        say(SCRIPT_NAME, problem)
    matched = machine_of_host(files, host)
    if chosen:
        machine, is_new = _picked_by_name(run, files, chosen, host)
    elif matched is not None:
        machine, is_new = matched, False
    elif files or problems:
        machine, is_new = _picked_by_person(run, files, host)
    else:
        machine, is_new = _first_file(run, host), True
    for other in files:
        if other.path != machine.path and machine_of_host([other], host) is not None:
            run.leave(f"Correct `{HOST_FIELD}` in {other.path}: it names this machine, whose file is {machine.path}")
    return machine, is_new
