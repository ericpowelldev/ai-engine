"""Fill in the values of the envs of every profile, from what was given, the process folder, the machine file, the env files, the environment, and the person's answers."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Sequence, Set, Tuple

from baseline.features.creating.env_entries import add_env_entries, move_secrets, stated_envs, write_env_values
from baseline.features.entry.script_output import say
from baseline.features.machines.machine_files import ENVS_FIELD, PROFILES_FIELD, MachineFile, set_value, stated_value, take_in_values
from baseline.features.modules.declaration import FILLED_WITH_PROCESS_FOLDER
from baseline.features.profiles.env_file import EnvValue, env_file_path
from baseline.features.setup.setup_run import SCRIPT_NAME, SetupRun
from baseline.features.setup.used_envs import UsedEnvs, UsedProfile, read_used_envs, without_extending
from lib.documents.value_text import value_text

# TYPES ---------------------------------------------------------------- #


@dataclass(frozen=True)
class GivenValue:
    """One value given with `--set`: for every profile when it names none."""

    profile: str
    name: str
    value: str


@dataclass(frozen=True)
class EnvUse:
    """How the profiles use one env: who names it, what it is, and whether it is a secret or the process folder itself."""

    name: str
    users: Tuple[str, ...]
    description: str
    is_secret: bool
    is_process_folder: bool


@dataclass(frozen=True)
class Difference:
    """A value of an env that the env files of some profiles state and the machine file states otherwise."""

    value: EnvValue
    stated: EnvValue
    profiles: List[UsedProfile] = field(default_factory=list)


# CONSTANTS ---------------------------------------------------------------- #

# How often the profiles are read again: each value can bring a module or a base profile, and with it new envs.
MAX_PASSES = 20

# HELPERS ---------------------------------------------------------------- #


def with_home(text: str, home: Path) -> str:
    """Give a value with the home folder in place of a `~` that starts it, with forward slashes."""
    if text == "~" or text.startswith(("~/", "~\\")):
        return (Path(home) / text[2:]).as_posix()
    return text


def _same(first: EnvValue, second: EnvValue) -> bool:
    """Tell whether two values are equal and of one type, so that 1 and true differ."""
    return type(first) is type(second) and first == second


def _names(profiles: Sequence[UsedProfile]) -> str:
    """Give the names of some profiles in one text."""
    return ", ".join(profile.name for profile in profiles)


def _names_stated_in(machine_file: MachineFile) -> Set[str]:
    """List every env that a machine file states a value for."""
    return set(machine_file.envs).union(*machine_file.profiles.values())


def _take_from(holder: Any, key: str, name: str) -> None:
    """Take a name out of the object under a key, and the object itself when that leaves it empty."""
    part = holder.get(key) if isinstance(holder, dict) else None
    if isinstance(part, dict) and name in part:
        del part[name]
        if not part:
            del holder[key]


def _take_out(machine_file: MachineFile, name: str) -> None:
    """Take every value of an env out of a machine file."""
    _take_from(machine_file.data, ENVS_FIELD, name)
    entries = machine_file.data.get(PROFILES_FIELD)
    for profile_name in list(entries) if isinstance(entries, dict) else []:
        _take_from(entries, profile_name, name)
        if not entries:
            del machine_file.data[PROFILES_FIELD]


# CORE - VALUE FILLER ---------------------------------------------------------------- #


class ValueFiller:
    """Settles one env after the other, each written to the env files at once, until the profiles name no new one."""

    def __init__(self, run: SetupRun, folders: Sequence[str], machine_file: MachineFile, given: Sequence[GivenValue], left_out: Sequence[str] = ()) -> None:
        """Start from the machine file and the env files as they were read. The answers to secrets have a file of their own that is never written. The profiles that the machine does not use only add their secrets."""
        self.run = run
        self.folders = folders
        self.left_out = left_out
        self.machine_file = machine_file
        self.given = given
        self.as_read = copy.deepcopy(machine_file)
        self.envs_as_read = {folder: stated_envs(Path(env_file_path(folder))) for folder in folders}
        self.secret_answers = MachineFile("", "", {})
        self.used = UsedEnvs()
        self.secrets: Set[str] = set()
        self.settled: Dict[str, EnvUse] = {}
        self.replaced: Dict[str, List[str]] = {}

    # Reading //

    def _read(self) -> None:
        """Read what the profiles use now. An env that turns out to be a secret after it was settled starts the machine file again from what was read."""
        self.used = read_used_envs(self.run, self.folders, self.left_out)
        self.secrets |= self.used.secrets
        if any(use.is_secret != (name in self.secrets) for name, use in self.settled.items()):
            self.machine_file.data = copy.deepcopy(self.as_read.data)
            self.settled.clear()
        if self._move_known_secrets():
            self._read()

    def _move_known_secrets(self) -> bool:
        """Move each known secret out of `envs` of the env files, with the value that it had there before this run and none that this run wrote, and tell whether there was one."""
        is_moved = False
        for folder, envs in self.envs_as_read.items():
            file = env_file_path(folder)
            problem = move_secrets(Path(file), self.secrets, envs)
            if problem:
                self.run.leave(f"Correct {file}, which could not be written: {problem}")
            is_moved = is_moved or problem == ""
        return is_moved

    def _is_unsure(self, name: str) -> bool:
        """Tell whether an env can still turn out to be a secret: a part of some profile was not read, and no loaded module declares the env."""
        return bool(self.used.unread) and name not in self.used.declared and name not in self.secrets

    def _is_kept_apart(self, name: str) -> bool:
        """Tell whether the values of an env are neither shown nor replaced, since it can be a secret. One that decides a chain or a module's folder cannot be, since no secret is filled in there."""
        return self._is_unsure(name) and not any(name in profile.deciding_envs for profile in self.used.profiles)

    def _has_deciding_left(self) -> bool:
        """Tell whether an env that decides a chain or a module's folder was not settled yet for a profile. Until then, not every secret is known."""
        return any(name not in self.settled or profile.name not in self.settled[name].users for profile in self.used.profiles for name in profile.deciding_envs)

    def _uses(self) -> List[EnvUse]:
        """List each env that is settled in this pass, in the order that the profiles name them: only those that decide a chain or a module's folder while one is left."""
        users: Dict[str, List[UsedProfile]] = {}
        is_deciding = self._has_deciding_left()
        for profile in self.used.profiles:
            for name in profile.deciding_envs if is_deciding else profile.envs:
                users.setdefault(name, []).append(profile)
        uses: List[EnvUse] = []
        for name, profiles in users.items():
            declared = [profile.envs[name] for profile in profiles]
            description = next((env.description for env in declared if env.description), "")
            is_secret = name in self.secrets
            is_process_folder = not is_secret and any(env.filled_with == FILLED_WITH_PROCESS_FOLDER for env in declared)
            uses.append(EnvUse(name, tuple(profile.name for profile in profiles), description, is_secret, is_process_folder))
        return uses

    def _users_of(self, use: EnvUse) -> List[UsedProfile]:
        """List the profiles that use an env."""
        return [profile for profile in self.used.profiles if profile.name in use.users]

    def _values_in_files(self, users: Sequence[UsedProfile], name: str) -> Dict[str, EnvValue]:
        """Map each profile that uses an env, or that such a profile extends, to the value that its own env file states."""
        reached = {folder for user in users for folder in user.folders}
        values = {profile.name: profile.own_value(name) for profile in self.used.profiles if profile.folder in reached}
        return {profile_name: value for profile_name, value in values.items() if value is not None}

    # Settling //

    def _use_given(self, name: str) -> None:
        """Put what was given for an env in the machine file: what holds for every profile first."""
        known = {profile.name for profile in self.used.profiles}
        for given in sorted((given for given in self.given if given.name == name), key=lambda given: bool(given.profile)):
            if not given.profile or given.profile in known:
                set_value(self.machine_file, name, with_home(given.value, self.run.machine.home), given.profile or None)

    def _is_given(self, profile: UsedProfile, name: str) -> bool:
        """Tell whether the value of an env was given for a profile, for one that it extends, or for all."""
        return any(given.name == name and (not given.profile or given.profile in profile.names) for given in self.given)

    def _differences(self, name: str, in_files: Dict[str, EnvValue]) -> List[Difference]:
        """List each value of the env files that the machine file states otherwise, with the profiles that have it."""
        found: List[Difference] = []
        for profile in self.used.profiles:
            value, stated = in_files.get(profile.name), stated_value(self.machine_file, profile.names, name)
            if value is None or stated is None or _same(value, stated) or self._is_given(profile, name):
                continue
            known = next((difference for difference in found if _same(difference.value, value) and _same(difference.stated, stated)), None)
            if known is None:
                known = Difference(value, stated)
                found.append(known)
            known.profiles.append(profile)
        return found

    def _settle_difference(self, use: EnvUse, difference: Difference) -> None:
        """Ask which of two values to keep, or without a terminal keep the machine file's and note what the other was."""
        names = _names(difference.profiles)
        if not self.run.questions.interactive:
            self.replaced.setdefault(use.name, []).append(f"{use.name} of {names} was {value_text(difference.value)!r} on this machine only, and is now {value_text(difference.stated)!r}, as {self.machine_file.path} states")
            return
        print(f"\n{use.name} of {names} has two values. Which one holds?")
        kept = self.run.questions.ask_choice([f"{value_text(difference.stated)!r}, from {self.machine_file.path}", f"{value_text(difference.value)!r}, from the {env_file_path('')} of {names}"])
        if kept == 0:
            return
        folders = {profile.folder for profile in difference.profiles}
        if all(folders.intersection(user.folders) for user in self._users_of(use)):
            set_value(self.machine_file, use.name, difference.value)
            return
        for profile in difference.profiles:
            set_value(self.machine_file, use.name, difference.value, profile.name)

    def _answer(self, use: EnvUse, label: str) -> str:
        """Ask for the value of an env, a secret unseen."""
        if use.is_secret:
            return self.run.questions.ask_secret(f"{label} (a secret, not shown): ")
        return with_home(self.run.questions.ask_text(f"{label}: "), self.run.machine.home)

    def _ask(self, use: EnvUse, store: MachineFile) -> None:
        """Ask for an env that has no value, once for every profile that lacks it, or for each of them when the answer does not hold for all."""
        environ = self.run.environ
        lacking = [profile for profile in self._users_of(use) if stated_value(store, profile.names, use.name) is None and profile.value_of(use.name, environ) is None]
        asked = without_extending(lacking)
        if not asked or not self.run.questions.interactive:
            return
        print(f"\n{use.name}" + (f": {use.description}" if use.description else ""))
        print(f"  Used by {_names(lacking)}. Press Enter when this machine has none.")
        value = self._answer(use, use.name)
        if len(asked) == 1 or self.run.questions.ask_yes(f"Is it the same for {_names(asked)}?"):
            answers = {profile.name: value for profile in asked}
            if not use.is_secret and use.name not in _names_stated_in(store):
                set_value(store, use.name, value)
                return
        else:
            answers = {profile.name: self._answer(use, f"{use.name} of {profile.name}") for profile in asked}
        for profile_name, answer in answers.items():
            set_value(store, use.name, answer, profile_name)

    # Writing //

    def _is_written(self, use: EnvUse, store: MachineFile, profile: UsedProfile, value: EnvValue) -> bool:
        """Tell whether a profile's own env file gets a value: when it states another one, or when it states none and no file of its chain gives the value, or the store states it for this very profile."""
        own = profile.own_value(use.name)
        if own is not None:
            is_open = not self._is_kept_apart(use.name) or self._is_given(profile, use.name)
            return is_open and not use.is_secret and not _same(own, value)
        if use.name in store.profiles.get(profile.name, {}):
            return True
        inherited = profile.value_of(use.name, {})
        return profile.name in use.users and (inherited is None or not _same(inherited, value))

    def _write(self, use: EnvUse, store: MachineFile, holders: Sequence[str]) -> None:
        """Write an env to the env file of each profile that needs it there, a base before the profiles that extend it."""
        for profile in self.used.profiles:
            value = stated_value(store, profile.names, use.name)
            if value is None or profile.name not in {*use.users, *holders} or not self._is_written(use, store, profile, value):
                continue
            file = env_file_path(profile.folder)
            values = {use.name: value}
            problem = write_env_values(Path(file), {} if use.is_secret else values, values if use.is_secret else {})
            if problem:
                self.run.leave(f"Correct {file}, which could not be written: {problem}")

    def _settle(self, use: EnvUse) -> None:
        """Find the value of one env for every profile that uses it, and write it."""
        store = self.secret_answers if use.is_secret else self.machine_file
        in_files = self._values_in_files(self._users_of(use), use.name)
        if use.is_process_folder:
            set_value(store, use.name, Path(self.run.process_folder).as_posix())
        elif not use.is_secret:
            self._use_given(use.name)
            take_in_values(store, {profile_name: {use.name: value} for profile_name, value in in_files.items()})
            for difference in self._differences(use.name, in_files):
                if self._is_kept_apart(use.name):
                    self.run.leave(f"Make {use.name} the same in {self.machine_file.path} and in the {env_file_path('')} of {_names(difference.profiles)}, or take it out of the first: it can be a secret, so setup neither showed nor changed the two values")
                else:
                    self._settle_difference(use, difference)
        self._ask(use, store)
        self._write(use, store, list(in_files))
        self.settled[use.name] = use

    # What Is Left //

    def _leave_unused_given(self) -> None:
        """Note each given value that was not used, and why, a secret's value never shown."""
        names = {profile.name for profile in self.used.profiles}
        for given in self.given:
            use = self.settled.get(given.name)
            if given.name in self.secrets:
                self.run.leave(f"{given.name} is a secret, so `--set` did not use it, since a shell keeps what was typed: run setup in a terminal, which asks for it unseen")
            elif use is None:
                self.run.leave(f"Correct `--set {given.name}=...`: no profile in use on this machine uses an env of that name")
            elif given.profile and given.profile not in names:
                self.run.leave(f"Correct `--set {given.profile}:{given.name}=...`: no profile in use on this machine has the name {given.profile}")
            elif use.is_process_folder:
                say(SCRIPT_NAME, f"`--set` did not change {given.name}, which is always the process folder itself")

    def _leave_unset(self) -> None:
        """Note each env that still has no value, and how to give it one."""
        for use in self.settled.values():
            lacking = without_extending([profile for profile in self._users_of(use) if profile.value_of(use.name, self.run.environ) is None])
            if not lacking:
                continue
            files = ", ".join(env_file_path(profile.folder) for profile in lacking)
            way = f"write it under `secrets` in {files}" if use.is_secret else f"pass `--set {use.name}=<value>`, with nothing after the `=` when this machine has none"
            described = f" ({use.description.rstrip('.')})" if use.description else ""
            self.run.leave(f"Set {use.name}{described}, used by {_names(lacking)}: run setup in a terminal, which asks for it, or {way}")

    def _hold_back_unsure(self) -> List[str]:
        """Take each env that has a value and can be a secret out of the machine file, unless the file stated it when it was read, and give the names."""
        parts = [self.machine_file.envs, *self.machine_file.profiles.values()]
        filled = {name for part in parts for name, value in part.items() if value != ""}
        names = [name for name in sorted(filled - _names_stated_in(self.as_read)) if self._is_unsure(name)]
        for name in names:
            _take_out(self.machine_file, name)
        return names

    def _leave_unread(self) -> None:
        """Note what was not read and can name a secret, with the envs that stay out of the machine file for it. What this machine lacks is only said, since nothing is to be done about it."""
        held = ", ".join(self._hold_back_unsure())
        wrong = [part.text for part in self.used.unread if not part.is_lacked]
        if wrong:
            until = f". Until then, {self.machine_file.path} does not get {held}" if held else ""
            self.run.leave(f"Correct what cannot be read, then run setup again, since it can declare an env a secret: {'; '.join(wrong)}{until}")
        elif held:
            say(SCRIPT_NAME, f"{self.machine_file.path} does not get {held}, which can be a secret of what this machine lacks: {'; '.join(part.text for part in self.used.unread)}")

    def _leave_rest(self) -> None:
        """Note what is left of the values, say which were replaced, and add each name that has none to the env files."""
        for name, lines in self.replaced.items():
            if name not in self.secrets:
                print("\n".join(lines))
        self._leave_unread()
        self._leave_unused_given()
        for name in sorted(self.secrets & _names_stated_in(self.as_read)):
            self.run.leave(f"Take {name} out of {self.as_read.path}: it is a secret, which is never shared and was not used from there")
        for folder in self.used.same_names:
            self.run.leave(f"Give the profile in {folder} a name of its own: another profile has it, so its values were not filled in")
        for profile in self.used.profiles:
            entries = add_env_entries(profile.folder, home_folder=str(self.run.machine.home), engine_root=str(self.run.engine_root), environ=self.run.environ, known_secrets=self.secrets)
            if entries.problem:
                self.run.leave(f"Correct {entries.file}, which could not be written: {entries.problem}")
        self._leave_unset()

    def fill(self) -> List[str]:
        """Settle every env until the profiles name no new one, and give the names of the profiles."""
        for _pass in range(MAX_PASSES):
            self._read()
            new = [use for use in self._uses() if self.settled.get(use.name) != use]
            if not new:
                break
            for use in new:
                self._settle(use)
        else:
            self.run.leave("Run setup again: the values that were filled in kept bringing new ones")
        self._leave_rest()
        return [profile.name for profile in self.used.profiles]
