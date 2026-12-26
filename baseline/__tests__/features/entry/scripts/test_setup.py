"""Tests of setting up a process folder, in a temporary engine root, a temporary home, and a temporary path: the first profile, the machine file, the values, the change to the machine, and what is left to do."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import contextlib
import io
import json
import shutil
import unittest
from pathlib import Path
from typing import Dict, List, Sequence

from baseline.__tests__.engine_test_helpers import remove_program, write_json, write_program
from baseline.__tests__.features.entry.scripts.temporary_engine_case import BRAND, FIXTURE_FACTS, FIXTURE_MODULE, TemporaryEngineTestCase
from baseline.features.creating.process_folder import IGNORE_FILE_NAME
from baseline.features.entry.script_output import FAILURE_EXIT_CODE
from baseline.features.entry.scripts import setup
from baseline.features.launching.launch_facts import PROGRAM_KEY
from baseline.features.launching.machine import bin_folder_of
from baseline.features.launching.plain_commands import PlainCommand, shell_function
from baseline.features.launching.shell_lines import escape_double_quoted
from baseline.features.machines.machine_files import DEFAULT_PROFILE_FIELD, ENVS_FIELD, HOST_FIELD, PROFILES_FIELD, PROFILES_USED_FIELD, SYSTEM_OS_FIELD, SYSTEM_OS_VERSION_FIELD
from baseline.features.modules.declaration import FILLED_WITH_PROCESS_FOLDER
from baseline.features.profiles.env_file import env_file_path
from baseline.features.profiles.known import list_known_profiles
from baseline.features.setup.env_values import GivenValue
from baseline.features.setup.questions import Questions
from baseline.file_names import LOCAL_FOLDER_NAME, MACHINES_FOLDER_NAME, MODULES_FOLDER_NAME, PROFILES_FOLDER_NAME, PROJECT_PROFILE_FOLDER_NAME
from lib.names.names import launcher_name

# CONSTANTS ---------------------------------------------------------------- #

HOST = "Oven-1.example"
MACHINE_NAME = "oven-1"
APP_VARIABLE = "BRANDX_APP_HOME"

# CORE - SETUP TEST CASE ---------------------------------------------------------------- #


class SetupCase(TemporaryEngineTestCase):
    """A process folder `work`, a shell, and the agent program on the path, so that a run leaves only what its test is about."""

    def setUp(self) -> None:
        super().setUp()
        self.system: Dict[str, str] = {}
        self.process = self.base / "work"
        self.startup_file = self.home / ".zshrc"
        write_program(self.programs / FIXTURE_FACTS[PROGRAM_KEY], "#!/bin/sh\n")

    def set_up(self, *options: str, answers: Sequence[str] = (), interactive: bool = False) -> int:
        """Run setup on the temporary machine with a person's answers, whose end is the end of the input, and keep its output, its stderr, and the prompts."""
        left = list(answers)
        self.prompts: List[str] = []

        def answer(prompt: str) -> str:
            """Give the next answer."""
            self.prompts.append(prompt)
            if not left:
                raise EOFError
            return left.pop(0)

        output, stderr = io.StringIO(), io.StringIO()
        environ = {"HOME": str(self.home), "PATH": str(self.programs), "SHELL": "/bin/zsh"}
        questions = Questions(interactive or bool(answers), answer, answer)
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(stderr):
            code = setup.main([str(self.process), *options], environ=environ, engine_root=str(self.engine), machine=self.machine(), questions=questions, host=HOST, system=self.system)
        self.output, self.stderr = output.getvalue(), stderr.getvalue()
        self.assertEqual(left, [])
        return code

    def profile(self, name: str, **parts: object) -> Path:
        """Write a profile of the process folder."""
        return self.make_profile(self.process / PROFILES_FOLDER_NAME / name, {"name": name, **parts})

    def profile_with_envs(self, name: str, envs: dict, **parts: object) -> Path:
        """Write a profile that loads a module of its own, which declares envs."""
        module = f"{name}-tools"
        write_json(self.process / MODULES_FOLDER_NAME / module / "module.json", {"name": module, "envs": envs})
        return self.profile(name, modules={module: f"../../{MODULES_FOLDER_NAME}/{module}"}, load_order=["...", module], **parts)

    def put_machine(self, name: str = MACHINE_NAME, **parts: object) -> Path:
        """Write a machine file, that of this machine by default."""
        file = self.process / MACHINES_FOLDER_NAME / f"{name}.json"
        write_json(file, {HOST_FIELD: HOST, **parts})
        return file

    def machine_data(self, name: str = MACHINE_NAME) -> dict:
        """Read a machine file."""
        return json.loads((self.process / MACHINES_FOLDER_NAME / f"{name}.json").read_text(encoding="utf-8"))

    def put_envs(self, profile: Path, **parts: dict) -> None:
        """Write the env file of a profile."""
        write_json(env_file_path(str(profile)), parts)

    def env_data(self, profile: Path) -> dict:
        """Read the env file of a profile, or give an empty object."""
        file = Path(env_file_path(str(profile)))
        return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}

    def everything(self) -> Dict[str, bytes]:
        """Give every file of the process folder and the home with its bytes, the engine left out."""
        return {str(path): path.read_bytes() for folder in (self.process, self.home) for path in folder.rglob("*") if path.is_file() and self.engine not in path.parents}


# CORE - FIRST PROFILE TESTS ---------------------------------------------------------------- #


class FirstProfileTest(SetupCase):
    def test_one_command_takes_a_new_user_to_a_launcher_and_a_second_run_changes_and_asks_nothing(self) -> None:
        self.assertEqual(self.set_up("--name", "bakery", "--yes"), 0)
        launcher = launcher_name(BRAND, "bakery")
        self.assertTrue((bin_folder_of(self.engine) / launcher).is_file())
        self.assertIn(escape_double_quoted(str(bin_folder_of(self.engine))), self.startup_file.read_text(encoding="utf-8"))
        self.assertIn(f"{LOCAL_FOLDER_NAME}/", (self.process / IGNORE_FILE_NAME).read_text(encoding="utf-8"))
        self.assertEqual(self.machine_data(), {HOST_FIELD: HOST.split(".")[0]})
        before = self.everything()
        self.assertEqual(self.set_up(interactive=True), 0)
        self.assertEqual((self.prompts, self.everything()), ([], before))
        self.assertIn(launcher, self.output)

    def test_without_a_terminal_a_missing_name_makes_nothing(self) -> None:
        self.assertEqual(self.set_up(), FAILURE_EXIT_CODE)
        self.assertIn("--name", self.stderr)
        self.assertFalse(self.process.exists())

    def test_a_person_is_asked_for_the_name_until_it_can_be_used_and_for_the_change_to_the_machine(self) -> None:
        self.assertEqual(self.set_up(answers=["My Work", "bakery", "", "", "n"]), FAILURE_EXIT_CODE)
        self.assertTrue((bin_folder_of(self.engine) / launcher_name(BRAND, "bakery")).is_file())
        self.assertFalse(self.startup_file.exists())
        self.assertIn(str(self.startup_file), self.output.split("Left to do:")[1])

    def test_a_name_that_no_profile_has_points_to_the_word_that_makes_another_one(self) -> None:
        self.profile("bakery")
        self.assertEqual(self.set_up("--name", "stall"), FAILURE_EXIT_CODE)
        self.assertIn("create-profile", self.stderr)

    def test_a_profile_of_a_project_is_left_out_and_the_engine_folder_is_refused(self) -> None:
        self.profile("bakery")
        project = self.make_profile(self.process / "shop" / PROJECT_PROFILE_FOLDER_NAME, {})
        self.assertEqual(self.set_up("--yes"), 0)
        self.assertNotIn(str(project), [entry.path for entry in list_known_profiles(self.engine)[0]])
        self.process = self.engine
        self.assertEqual(self.set_up(), FAILURE_EXIT_CODE)
        self.assertIn("engine's own folder", self.stderr)


# CORE - MACHINE TESTS ---------------------------------------------------------------- #


class MachineTest(SetupCase):
    def test_an_unknown_machine_stops_with_the_choices_and_a_chosen_one_gets_this_host(self) -> None:
        self.profile("bakery")
        self.put_machine("till", host="TILL")
        self.assertEqual(self.set_up(), FAILURE_EXIT_CODE)
        self.assertIn("till", self.stderr)
        self.assertIn("--machine", self.stderr)
        self.assertEqual(self.set_up("--machine", "till", "--yes"), 0)
        self.assertEqual(self.machine_data("till"), {HOST_FIELD: HOST.split(".")[0]})
        self.assertIn("till.json", self.output.split("Left to do:")[1])

    def test_a_profile_that_the_machine_does_not_use_is_left_alone_and_an_unknown_name_is_left_to_do(self) -> None:
        bakery, stall = (self.profile_with_envs(name, {"OVEN": {}}) for name in ("bakery", "stall"))
        self.put_machine(**{PROFILES_USED_FIELD: ["bakery"], ENVS_FIELD: {"OVEN": "hot"}})
        self.assertEqual(self.set_up("--yes"), 0, self.output)
        self.assertEqual([entry.path for entry in list_known_profiles(self.engine)[0]], [str(bakery)])
        self.assertFalse((stall / LOCAL_FOLDER_NAME).exists())
        self.assertNotIn("stall", self.output)
        self.put_machine(**{PROFILES_USED_FIELD: ["bakery", "market"], ENVS_FIELD: {"OVEN": "hot"}})
        self.assertEqual(self.set_up("--yes"), FAILURE_EXIT_CODE)
        self.assertIn("market", self.output)

    def test_what_the_machine_runs_on_is_stated_and_follows_an_upgrade(self) -> None:
        self.profile("bakery")
        self.put_machine(ssh="oven")
        for version in ("1", "2"):
            self.system = {SYSTEM_OS_FIELD: "mac", SYSTEM_OS_VERSION_FIELD: version}
            self.assertEqual(self.set_up("--yes"), 0, self.output)
            self.assertEqual(self.machine_data(), {HOST_FIELD: HOST, **self.system, "ssh": "oven"})
            self.assertIn(f"Share {self.process}", self.output)
        self.system = {}
        self.assertEqual(self.set_up("--yes"), 0, self.output)
        self.assertEqual(list(self.machine_data()), [HOST_FIELD, SYSTEM_OS_FIELD, SYSTEM_OS_VERSION_FIELD, "ssh"])

    def test_a_person_picks_a_new_machine_beside_the_others(self) -> None:
        self.profile("bakery")
        self.put_machine("till", host="TILL")
        self.assertEqual(self.set_up("--yes", answers=["2", "till", "mixer", ""]), 0)
        self.assertEqual(self.machine_data("till")[HOST_FIELD], "TILL")
        self.assertEqual(self.machine_data("mixer")[HOST_FIELD], HOST.split(".")[0])

    def test_a_launcher_name_that_another_program_has_and_a_missing_agent_program_are_left_to_do(self) -> None:
        self.profile("bakery")
        write_program(self.programs / launcher_name(BRAND, "bakery"), "#!/bin/sh\n")
        self.assertEqual(self.set_up(), FAILURE_EXIT_CODE)
        self.assertIn(f"Take {self.programs} off the path", self.output)
        remove_program(self.programs / launcher_name(BRAND, "bakery"))
        remove_program(self.programs / FIXTURE_FACTS[PROGRAM_KEY])
        self.assertEqual(self.set_up("--yes"), FAILURE_EXIT_CODE)
        self.assertIn(f"Install the agent program {FIXTURE_FACTS[PROGRAM_KEY]}", self.output)

    def add_desktop_app(self) -> None:
        """Give the agent of the temporary engine a desktop app."""
        connectors = self.engine / MODULES_FOLDER_NAME / FIXTURE_MODULE.name / "features" / "agent" / "wiring" / BRAND / "connectors.py"
        connectors.write_text(connectors.read_text(encoding="utf-8").replace("LAUNCH_FACTS = {", f'LAUNCH_FACTS = {{"desktop": {{"variable": "{APP_VARIABLE}"}}, ', 1), encoding="utf-8")

    def test_the_default_profile_is_asked_for_once_and_the_plain_command_and_the_desktop_app_point_at_the_wired_folder(self) -> None:
        self.add_desktop_app()
        bakery = self.profile("bakery")
        self.assertEqual(self.set_up("--yes", answers=["", "1"]), 0)
        self.assertEqual(self.machine_data()[DEFAULT_PROFILE_FIELD], "bakery")
        self.assertIn(f'{APP_VARIABLE}="{escape_double_quoted(str(self.wired_folder(bakery)))}"', self.startup_file.read_text(encoding="utf-8"))
        function = shell_function(PlainCommand(FIXTURE_FACTS[PROGRAM_KEY], launcher_name(BRAND, "bakery")))
        self.assertIn(function, self.startup_file.read_text(encoding="utf-8").splitlines())
        self.assertEqual(self.set_up("--default-profile", "stall"), FAILURE_EXIT_CODE)
        self.assertEqual(self.machine_data()[DEFAULT_PROFILE_FIELD], "bakery")

    def test_a_profile_whose_agent_has_only_its_own_command_is_offered_as_the_default(self) -> None:
        self.profile("bakery")
        self.assertEqual(self.set_up("--yes", answers=["", "1"]), 0, self.output)
        self.assertEqual(self.machine_data()[DEFAULT_PROFILE_FIELD], "bakery")
        function = shell_function(PlainCommand(FIXTURE_FACTS[PROGRAM_KEY], launcher_name(BRAND, "bakery")))
        self.assertIn(function, self.startup_file.read_text(encoding="utf-8").splitlines())

    def test_an_interrupt_after_the_machine_file_is_written_leaves_what_a_later_run_does_not_ask_or_say(self) -> None:
        self.add_desktop_app()
        self.profile("bakery")
        for answers, option in (([], "--default-profile"), (["1"], "--yes")):
            with self.subTest(answers=answers):
                shutil.rmtree(self.process / MACHINES_FOLDER_NAME, ignore_errors=True)
                self.assertEqual(self.set_up("--machine", MACHINE_NAME, answers=answers, interactive=True), FAILURE_EXIT_CODE)
                left = self.output.split("Left to do:")[1]
                for text in (option, f"{MACHINE_NAME}.json", str(self.startup_file)):
                    self.assertIn(text, left)
                self.assertEqual(len(self.prompts), len(answers) + 1)
                self.assertTrue((bin_folder_of(self.engine) / launcher_name(BRAND, "bakery")).is_file())


# CORE - VALUE TESTS ---------------------------------------------------------------- #


class ValueTest(SetupCase):
    def test_a_filled_in_machine_file_gives_each_profile_its_values_and_stays_as_it_is(self) -> None:
        profiles = [self.profile_with_envs(name, {"OVEN": {}, "TILL": {}}) for name in ("bakery", "stall")]
        file = self.put_machine(**{DEFAULT_PROFILE_FIELD: "stall", ENVS_FIELD: {"OVEN": "hot", "UNUSED": "kept"}, PROFILES_FIELD: {"bakery": {"TILL": "left"}, "stall": {"TILL": ""}}})
        before = file.read_bytes()
        self.assertEqual(self.set_up("--yes"), 0, self.output)
        self.assertEqual([self.env_data(profile) for profile in profiles], [{"envs": {"OVEN": "hot", "TILL": "left"}}, {"envs": {"OVEN": "hot", "TILL": ""}}])
        self.assertEqual(file.read_bytes(), before)
        self.put_machine(**{DEFAULT_PROFILE_FIELD: "market", ENVS_FIELD: {"OVEN": "hot", "TILL": ""}})
        self.assertEqual(self.set_up(), FAILURE_EXIT_CODE)
        self.assertIn(DEFAULT_PROFILE_FIELD, self.output)
        self.assertEqual(self.machine_data()[DEFAULT_PROFILE_FIELD], "market")

    def test_a_profile_that_extends_another_states_only_what_is_its_own(self) -> None:
        bakery = self.profile_with_envs("bakery", {"OVEN": {}, "TILL": {}})
        cakes = self.profile_with_envs("cakes", {"TIN": {}}, extends="{{ENV:BASE}}")
        options = ("--set", f"BASE={bakery}", "--set", "OVEN=hot", "--set", "TILL=a", "--set", "cakes:TILL=b", "--set", "TIN=~/tin")
        self.assertEqual(self.set_up("--yes", *options), 0, self.output)
        self.assertEqual(self.env_data(bakery), {"envs": {"OVEN": "hot", "TILL": "a"}})
        self.assertEqual(self.env_data(cakes), {"envs": {"BASE": str(bakery), "TILL": "b", "TIN": f"{self.home.as_posix()}/tin"}})
        self.assertEqual(self.machine_data()[PROFILES_FIELD], {"cakes": {"TILL": "b"}})

    def test_values_of_env_files_are_taken_in_and_unused_names_stay_where_they_are(self) -> None:
        bakery, stall = (self.profile_with_envs(name, {"OVEN": {}, "TILL": {}}) for name in ("bakery", "stall"))
        self.put_envs(bakery, envs={"OVEN": "hot", "TILL": "a", "OLD": "x"})
        self.put_envs(stall, envs={"TILL": "b"})
        self.assertEqual(self.set_up("--yes"), 0, self.output)
        data = self.machine_data()
        self.assertEqual((data[ENVS_FIELD], data[PROFILES_FIELD]), ({"OVEN": "hot"}, {"bakery": {"TILL": "a"}, "stall": {"TILL": "b"}}))
        self.assertEqual((self.env_data(bakery)["envs"]["OLD"], self.env_data(stall)["envs"]["OVEN"]), ("x", "hot"))

    def test_a_secret_that_only_a_later_pass_declares_stays_out_of_the_machine_file(self) -> None:
        write_json(self.base / "till" / "module.json", {"name": "till", "envs": {"CODE": {"secret": True}, "KEY": {"secret": True}, "PIN": {"secret": True}}})
        bakery = self.profile("bakery", description="Uses {{ENV:KEY}}.", modules={"till": "{{ENV:TILL_FOLDER}}"}, load_order=["...", "till"])
        self.put_envs(bakery, envs={"KEY": "own-key"})
        self.put_machine(envs={"PIN": "shared-pin"})
        options = ("--yes", "--set", f"TILL_FOLDER={self.base / 'till'}", "--set", "CODE=typed-code")
        self.assertEqual(self.set_up(*options), FAILURE_EXIT_CODE)
        self.assertEqual(self.machine_data()[ENVS_FIELD], {"PIN": "shared-pin", "TILL_FOLDER": str(self.base / "till")})
        self.assertEqual(self.env_data(bakery), {"envs": {"TILL_FOLDER": str(self.base / "till")}, "secrets": {"CODE": None, "KEY": "own-key", "PIN": None}})
        for text in ("CODE is a secret", "Take PIN out of"):
            self.assertIn(text, self.output)
        self.assertNotIn("typed-code", self.output + self.stderr)
        self.set_up(answers=["my-code", "my-pin"])
        self.assertEqual(self.env_data(bakery)["secrets"], {"CODE": "my-code", "KEY": "own-key", "PIN": "my-pin"})
        self.assertNotIn("my-", json.dumps(self.machine_data()) + self.output + self.stderr)

    def test_a_secret_that_only_a_left_out_profile_declares_or_may_declare_stays_out_of_the_machine_file(self) -> None:
        bakery = self.profile("bakery", description="Uses {{ENV:KEY}}.")
        self.profile_with_envs("stall", {"KEY": {"secret": True}})
        for stall_modules in (None, {"till": "{{ENV:TILL_FOLDER}}"}):
            with self.subTest(stall_modules=stall_modules):
                if stall_modules:
                    self.profile("stall", modules=stall_modules, load_order=["...", "till"])
                self.put_envs(bakery, envs={"KEY": "own-key"})
                self.put_machine(**{PROFILES_USED_FIELD: ["bakery"]})
                self.assertEqual(self.set_up("--yes"), 0, self.output)
                self.assertNotIn("KEY", json.dumps(self.machine_data()))
                self.assertNotIn("own-key", self.output + self.stderr)

    def test_a_given_value_that_turns_out_to_be_a_secret_is_dropped_and_what_stood_there_is_moved(self) -> None:
        write_json(self.base / "till" / "module.json", {"name": "till", "envs": {"KEY": {"secret": True}, "OVEN": {}}})
        stall = self.profile("stall", modules={"till": "{{ENV:TILL_FOLDER}}"}, load_order=["...", "till"])
        bakery, cakes = (self.profile(name, extends="{{ENV:KEY}}") for name in ("bakery", "cakes"))
        self.put_envs(stall, envs={"KEY": "old-key", "OVEN": "hot"})
        self.put_envs(bakery, envs={"KEY": "own-key"})
        self.assertEqual(self.set_up("--yes", "--set", "KEY=typed-key", "--set", f"TILL_FOLDER={self.base / 'till'}"), FAILURE_EXIT_CODE)
        data = [self.env_data(profile) for profile in (stall, bakery, cakes)]
        self.assertEqual([part["secrets"] for part in data], [{"KEY": "old-key"}, {"KEY": "own-key"}, {"KEY": None}])
        self.assertTrue(all("KEY" not in part.get("envs", {}) for part in data))
        self.assertEqual(self.machine_data()[ENVS_FIELD], {"OVEN": "hot"})
        self.assertIn("KEY is a secret, so `--set` did not use it", self.output)
        self.assertNotIn("-key", self.output + self.stderr)

    def test_while_a_module_is_not_read_an_env_that_only_a_value_uses_is_neither_shared_nor_shown(self) -> None:
        till = self.base / "till" / "module.json"
        bakery = self.profile("bakery", description="Uses {{ENV:HOURS}}, {{ENV:KEY}}, and {{ENV:SIGN}}.", modules={"till": "{{ENV:TILL_FOLDER}}"}, load_order=["...", "till"])
        own = {"HOURS": "own-hours", "KEY": "own-key", "SIGN": "own-sign"}
        self.put_envs(bakery, envs=own)
        self.put_machine(envs={"SIGN": "shut"})
        given = f"TILL_FOLDER={till.parent}"
        write_json(till, {"name": "till", "envs": {"KEY": "secret"}})
        for options, reason in (((), "TILL_FOLDER, which is not set"), (("--set", given), "form that cannot be used"), (("--set", f"{given}-gone"), "cannot read module.json")):
            with self.subTest(reason=reason):
                self.assertEqual(self.set_up("--yes", *options), FAILURE_EXIT_CODE)
                self.assertEqual(self.machine_data()[ENVS_FIELD], {"SIGN": "shut"})
                self.assertEqual({name: self.env_data(bakery)["envs"][name] for name in own}, own)
                left = self.output.split("Left to do:")[1]
                for text in ("the module till of the profile bakery", reason, "HOURS, KEY", "Make SIGN the same"):
                    self.assertIn(text, left)
                self.assertNotIn("own-", self.output + self.stderr)

        write_json(till, {"name": "till", "envs": {"KEY": {"secret": True}}})
        self.put_machine(envs={"SIGN": "shut", "TILL_FOLDER": str(till.parent)})
        self.assertEqual(self.set_up("--yes"), 0, self.output)
        shared = {"HOURS": "own-hours", "SIGN": "shut", "TILL_FOLDER": str(till.parent)}
        self.assertEqual(self.machine_data()[ENVS_FIELD], shared)
        self.assertEqual(self.env_data(bakery), {"envs": shared, "secrets": {"KEY": "own-key"}})
        self.assertNotIn("own-key", self.output + self.stderr)

    def test_a_module_that_the_machine_lacks_keeps_an_env_apart_and_leaves_nothing_to_do(self) -> None:
        bakery = self.profile("bakery", description="Uses {{ENV:KEY}}.", modules={"till": "{{ENV:TILL_FOLDER}}"}, load_order=["...", "till"])
        self.put_envs(bakery, envs={"KEY": "own-key"})
        self.assertEqual(self.set_up("--yes", "--set", "TILL_FOLDER="), 0, self.output)
        self.assertEqual(self.machine_data()[ENVS_FIELD], {"TILL_FOLDER": ""})
        self.assertIn("does not get KEY", self.stderr)
        self.assertNotIn("own-key", self.output + self.stderr)

    def test_while_a_base_or_an_env_file_is_not_read_an_env_of_a_value_stays_out_of_the_machine_file(self) -> None:
        bakery = self.profile("bakery", description="Uses {{ENV:KEY}}.", extends="../gone")
        self.put_envs(bakery, envs={"KEY": "own-key"})
        self.assertEqual(self.set_up("--yes"), FAILURE_EXIT_CODE)
        self.assertIn("the profile that bakery extends", self.output)
        self.assertNotIn(ENVS_FIELD, self.machine_data())
        self.profile("bakery", description="Uses {{ENV:KEY}}.")
        broken = Path(env_file_path(str(self.profile("stall"))))
        broken.parent.mkdir(parents=True)
        broken.write_text('{"secrets": {"KEY": "own-key"', encoding="utf-8")
        self.assertEqual(self.set_up("--yes"), FAILURE_EXIT_CODE)
        self.assertIn(str(broken), self.output)
        self.assertNotIn(ENVS_FIELD, self.machine_data())
        self.assertNotIn("own-key", self.output + self.stderr)

    def test_an_env_file_that_differs_gives_way_to_the_machine_file_unless_a_person_keeps_it(self) -> None:
        bakery = self.profile_with_envs("bakery", {"OVEN": {}})
        self.put_machine(envs={"OVEN": "hot"})
        self.put_envs(bakery, envs={"OVEN": "cold"})
        self.assertEqual(self.set_up("--yes", answers=["2"]), 0, self.output)
        self.assertEqual((self.machine_data()[ENVS_FIELD], self.env_data(bakery)["envs"]), ({"OVEN": "cold"}, {"OVEN": "cold"}))
        self.put_machine(envs={"OVEN": "hot"})
        self.assertEqual(self.set_up(), 0, self.output)
        self.assertEqual((self.machine_data()[ENVS_FIELD], self.env_data(bakery)["envs"]), ({"OVEN": "hot"}, {"OVEN": "hot"}))
        self.assertIn("cold", self.output)

    def test_without_a_terminal_an_env_with_no_value_is_left_to_do_until_it_is_given(self) -> None:
        bakery = self.profile_with_envs("bakery", {"OVEN": {"description": "The oven."}})
        self.assertEqual(self.set_up("--yes", "--set", "NOPE=1"), FAILURE_EXIT_CODE)
        self.assertEqual(self.env_data(bakery), {"envs": {"OVEN": None}})
        for text in ("OVEN (The oven)", "--set NOPE"):
            self.assertIn(text, self.output.split("Left to do:")[1])
        self.assertEqual(self.set_up("--set", "OVEN="), 0, self.output)
        self.assertEqual(self.env_data(bakery), {"envs": {"OVEN": ""}})

    def test_one_question_serves_every_profile_or_each_one_and_an_interrupt_keeps_the_answers(self) -> None:
        bakery, stall = (self.profile_with_envs(name, {"OVEN": {}, "TILL": {}, "TIN": {}}) for name in ("bakery", "stall"))
        self.put_machine()
        self.assertEqual(self.set_up(answers=["hot", "y", "x", "n", "a", ""]), FAILURE_EXIT_CODE)
        self.assertEqual(len(self.stderr.splitlines()), 1)
        self.assertEqual([self.env_data(profile)["envs"] for profile in (bakery, stall)], [{"OVEN": "hot", "TILL": "a"}, {"OVEN": "hot", "TILL": ""}])
        self.assertEqual(self.set_up("--yes", answers=["~/tin", ""]), 0, self.output)
        data = self.machine_data()
        self.assertEqual((data[ENVS_FIELD], data[PROFILES_FIELD]), ({"OVEN": "hot", "TIN": f"{self.home.as_posix()}/tin"},{"bakery": {"TILL": "a"}, "stall": {"TILL": ""}}))

    def test_after_a_move_the_process_folder_and_the_launchers_are_corrected_with_no_question(self) -> None:
        self.process.mkdir()
        self.engine = Path(shutil.move(str(self.engine), str(self.process / "engine")))
        self.profile_with_envs("bakery", {"PLACE": {"filled_with": FILLED_WITH_PROCESS_FOLDER}})
        self.assertEqual(self.set_up("--yes"), 0, self.output)
        self.assertEqual(self.machine_data()[ENVS_FIELD], {"PLACE": self.process.as_posix()})
        old = self.process
        self.process = Path(shutil.move(str(old), str(self.base / "moved")))
        self.engine = self.process / "engine"
        self.assertEqual(self.set_up("--yes", interactive=True), 0, self.output)
        self.assertEqual(self.prompts, [])
        self.assertEqual(self.machine_data()[ENVS_FIELD], {"PLACE": self.process.as_posix()})
        self.assertEqual(self.env_data(self.process / PROFILES_FOLDER_NAME / "bakery"), {"envs": {"PLACE": self.process.as_posix()}})
        texts = [(bin_folder_of(self.engine) / launcher_name(BRAND, "bakery")).read_text(encoding="utf-8"), self.startup_file.read_text(encoding="utf-8")]
        new_text, old_text = (escape_double_quoted(str(folder)) for folder in (self.process, old))
        self.assertTrue(all(new_text in text and old_text not in text for text in texts))


# CORE - ARGUMENT TESTS ---------------------------------------------------------------- #


class ArgumentTest(unittest.TestCase):
    def test_a_given_value_may_hold_both_marks(self) -> None:
        self.assertEqual(setup.read_given_value("OVEN=D:/x=y"), GivenValue("", "OVEN", "D:/x=y"))
        self.assertEqual(setup.read_given_value("cakes:OVEN="), GivenValue("cakes", "OVEN", ""))
        for text in ("OVEN", "=x", "cakes:=x", "1OVEN=x"):
            with self.subTest(text=text), self.assertRaises(setup.argparse.ArgumentTypeError):
                setup.read_given_value(text)


if __name__ == "__main__":
    unittest.main()
