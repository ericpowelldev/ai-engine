"""Tests of the connector that installs the plugins that the written settings enable, with only a fake program on a temporary path."""

# IMPORTS ---------------------------------------------------------------- #

import datetime
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import List, Optional, Tuple
from unittest import mock

from baseline.__tests__.engine_test_helpers import wiring_file, write_program
from baseline.connectors.session_context import Handoffs
from baseline.connectors.wiring_load import PHASE_LAST, load_wiring
from baseline.file_names import WIRING_LOG_FILE_NAME
from baseline.issues.issues import Issues
from baseline.wired_folder.location import wired_folder_of
from baseline.wired_folder.log import read_log
from baseline.wired_folder.unwire import unwire_wired_folders
from baseline.wired_folder.writer import ACTION_CREATE, ACTION_REMOVE, Change, Writer

from .wiring_test_kit import BRAND, MODULE_FOLDER, MODULE_KEY, PROFILE_NAME, connector_context

# CONSTANTS ---------------------------------------------------------------- #

DAY = datetime.date(2030, 6, 15)
NEXT_DAY = DAY + datetime.timedelta(days=1)
OPTIONS = {"install_plugins": True, "plugin_install_seconds": 30}
DEFAULT_OPTIONS = json.loads((MODULE_FOLDER / "module.json").read_text(encoding="utf-8"))["options"]

# A fake of the agent's program: it logs its configuration folder and its arguments, sleeps when its arguments hold the slow text, and fails when they hold the failing text.
FAKE_PROGRAM = """#!/bin/sh
printf '%s|%s\\n' "${CONFIG_VARIABLE}" "$*" >> "$FAKE_PROGRAM_LOG"
if [ -n "$FAKE_PROGRAM_SLOW" ]; then
  case "$*" in
    *"$FAKE_PROGRAM_SLOW"*) /bin/sleep 5 ;;
  esac
fi
if [ -n "$FAKE_PROGRAM_FAIL" ]; then
  case "$*" in
    *"$FAKE_PROGRAM_FAIL"*) exit 1 ;;
  esac
fi
exit 0
"""

# HELPERS ---------------------------------------------------------------- #


def written_settings(plugins: dict, marketplaces: Optional[dict] = None) -> dict:
    """Build the settings of a written settings file with the plugins that are enabled and the marketplaces that are declared."""
    settings = {"enabledPlugins": plugins}
    if marketplaces:
        settings["extraKnownMarketplaces"] = marketplaces
    return settings


# CORE - PLUGINS TESTS ---------------------------------------------------------------- #


class PluginsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.plugins = wiring_file(MODULE_FOLDER, BRAND, "plugins")
        cls.settings_file = wiring_file(MODULE_FOLDER, BRAND, "settings_file")
        cls.launch_facts = wiring_file(MODULE_FOLDER, BRAND, "launch_facts")

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.abspath(temp.name))
        self.profile = self.root / PROFILE_NAME
        self.wired = wired_folder_of(self.profile, BRAND)
        self.home = self.root / "home"
        self.bin = self.root / "bin"
        self.wired.mkdir(parents=True)
        for folder in (self.home, self.bin):
            folder.mkdir()
        self.calls = self.root / "calls.txt"
        program = self.bin / self.launch_facts.PROGRAM
        write_program(program, FAKE_PROGRAM.replace("CONFIG_VARIABLE", self.launch_facts.CONFIG_FOLDER_VARIABLE))
        self.set_environment(PATH=str(self.bin), HOME=str(self.home), USERPROFILE=str(self.home), FAKE_PROGRAM_LOG=str(self.calls), FAKE_PROGRAM_FAIL="", FAKE_PROGRAM_SLOW="")
        self.assertEqual(str(program), shutil.which(self.launch_facts.PROGRAM))
        self.set_day(DAY)

    def set_day(self, day: datetime.date) -> None:
        """Set the date that the connector reads as today."""
        patcher = mock.patch.object(self.plugins, "today", return_value=day)
        patcher.start()
        self.addCleanup(patcher.stop)

    def set_environment(self, **values: str) -> None:
        """Set variables of the environment for this test."""
        patcher = mock.patch.dict(os.environ, values)
        patcher.start()
        self.addCleanup(patcher.stop)

    def wire(self, settings: Optional[dict], options: Optional[dict] = None, dry_run: bool = False) -> Tuple[Issues, List[Change]]:
        """Run the connector in a last-phase context, with the written settings handed when given, then finish the writer, giving the issues and the writer's changes."""
        issues = Issues()
        handoffs = Handoffs()
        if settings is not None:
            handoffs.hand(self.settings_file.SETTINGS_WRITTEN_HANDOFF, {"path": self.settings_file.SETTINGS_FILE, "settings": settings}, MODULE_KEY)
        writer = Writer(self.wired, dry_run=dry_run, brand=BRAND, profile=PROFILE_NAME)
        self.plugins.install_plugins(connector_context(self.root, "install_plugins", PHASE_LAST, writer, issues, handoffs=handoffs, settings=OPTIONS if options is None else options))
        return issues, writer.finish(issues)

    def run_connector(self, settings: Optional[dict], options: Optional[dict] = None, dry_run: bool = False) -> Issues:
        """Run the connector and finish the writer, giving the issues."""
        return self.wire(settings, options, dry_run)[0]

    def recorded_calls(self) -> list:
        """Give each call of the fake program as its configuration folder and its arguments."""
        if not self.calls.exists():
            return []
        return [tuple(line.split("|", 1)) for line in self.calls.read_text().splitlines()]

    def recorded_arguments(self) -> list:
        """Give the arguments of each call of the fake program."""
        return [arguments for _folder, arguments in self.recorded_calls()]

    def recorded_failures(self) -> dict:
        """Give the failed attempts on file in the wired folder as plugin to date, or none when there is no file."""
        path = self.wired / self.plugins.failures_path(MODULE_KEY)
        return json.loads(path.read_text())[self.plugins.FAILURES_KEY] if path.exists() else {}

    def mark_installed(self, plugins: list) -> None:
        """Write the file in which the agent lists the plugins it installed."""
        (self.wired / "plugins").mkdir(exist_ok=True)
        (self.wired / "plugins" / "installed_plugins.json").write_text(json.dumps({"plugins": {name: [{}] for name in plugins}}))

    def test_an_enabled_plugin_that_is_missing_is_installed_with_the_wired_folder_as_the_configuration_folder(self) -> None:
        issues = self.run_connector(written_settings({"a@m": True, "b@m": False}))
        self.assertEqual(self.recorded_calls(), [(str(self.wired.resolve()), "plugin install a@m")])
        self.assertEqual(len(issues), 0)

    def test_the_last_phase_writes_the_settings_file_and_then_installs_its_plugins(self) -> None:
        issues = Issues()
        handoffs = Handoffs()
        handoffs.hand(self.settings_file.SETTINGS_HANDOFF, {"settings": written_settings({"a@m": True})}, "kitchen")
        writer = Writer(self.wired, brand=BRAND, profile=PROFILE_NAME)
        (wiring,) = load_wiring([SimpleNamespace(key=MODULE_KEY, folder=str(MODULE_FOLDER))], BRAND, issues)
        for connector in wiring.connectors[PHASE_LAST]:
            connector.function(connector_context(self.root, connector.name, PHASE_LAST, writer, issues, handoffs=handoffs, settings=OPTIONS))
        self.assertEqual(self.recorded_arguments(), ["plugin install a@m"])
        self.assertEqual(issues.as_dicts(), [])

    def test_a_declared_marketplace_is_added_once_before_its_first_plugin(self) -> None:
        declared = {"m": {"source": {"source": "github", "repo": "owner/repo"}}}
        self.run_connector(written_settings({"a@m": True, "b@m": True}, declared))
        self.assertEqual(self.recorded_arguments(), ["plugin marketplace add owner/repo", "plugin install a@m", "plugin install b@m"])

    def test_a_marketplace_with_no_source_is_an_issue_and_its_plugin_is_not_installed(self) -> None:
        issues = self.run_connector(written_settings({"a@m": True}, {"m": {"source": {"source": "unknown"}}}))
        self.assertEqual(self.recorded_calls(), [])
        self.assertEqual(len(issues), 1)

    def test_a_failed_install_is_an_issue_of_this_connector_naming_the_plugin_and_the_next_plugin_goes_on(self) -> None:
        self.set_environment(FAKE_PROGRAM_FAIL="install a@m")
        issues = self.run_connector(written_settings({"a@m": True, "b@m": True}))
        self.assertEqual(len(self.recorded_calls()), 2)
        (found,) = issues.as_dicts()
        self.assertIn("a@m", found["message"])
        self.assertEqual(found["source"], f"module {MODULE_KEY}, connector install_plugins")

    def test_a_failed_marketplace_add_skips_its_plugins_with_one_issue_each(self) -> None:
        self.set_environment(FAKE_PROGRAM_FAIL="marketplace add")
        issues = self.run_connector(written_settings({"a@m": True, "b@m": True}, {"m": {"source": "owner/repo"}}))
        self.assertEqual(len(self.recorded_calls()), 1)
        self.assertEqual(len(issues), 2)

    def test_a_missing_program_is_an_issue(self) -> None:
        self.set_environment(PATH=str(self.home))
        issues = self.run_connector(written_settings({"a@m": True}))
        self.assertEqual(len(issues), 1)
        self.assertIn(self.launch_facts.PROGRAM, issues.as_dicts()[0]["message"])

    def test_a_dry_run_runs_nothing_and_records_nothing(self) -> None:
        issues = self.run_connector(written_settings({"a@m": True}), dry_run=True)
        self.assertEqual(self.recorded_calls(), [])
        self.assertEqual(len(issues), 0)
        self.assertEqual(self.recorded_failures(), {})

    def test_the_option_set_to_false_runs_nothing_and_a_value_that_is_no_boolean_takes_its_default_with_one_issue(self) -> None:
        self.assertEqual(len(self.run_connector(written_settings({"a@m": True}), {**OPTIONS, "install_plugins": False})), 0)
        self.assertEqual(self.recorded_calls(), [])
        issues = self.run_connector(written_settings({"a@m": True}), {**OPTIONS, "install_plugins": "no"})
        self.assertEqual(len(issues), 1)
        self.assertIn("so its default applies", issues.as_dicts()[0]["message"])
        self.assertEqual(self.recorded_arguments(), ["plugin install a@m"] if DEFAULT_OPTIONS["install_plugins"] else [])

    def test_a_plugin_that_is_installed_already_runs_nothing(self) -> None:
        self.mark_installed(["a@m"])
        self.run_connector(written_settings({"a@m": True}))
        self.assertEqual(self.recorded_calls(), [])

    def test_no_written_settings_runs_nothing(self) -> None:
        self.assertEqual(len(self.run_connector(None)), 0)
        self.assertEqual(self.recorded_calls(), [])

    def test_a_spent_budget_stops_the_list_and_one_issue_names_the_plugins_left(self) -> None:
        self.set_environment(FAKE_PROGRAM_SLOW="install a@m")
        issues = self.run_connector(written_settings({"a@m": True, "b@m": True, "c@m": True}), {**OPTIONS, "plugin_install_seconds": 0.5})
        self.assertEqual(self.recorded_arguments(), ["plugin install a@m"])
        messages = [found["message"] for found in issues.as_dicts()]
        self.assertEqual(len(messages), 2)
        self.assertIn("a@m", messages[0])
        self.assertIn("took longer than 0.5 seconds", messages[0])
        self.assertIn(self.plugins.BUDGET_OPTION, messages[1])
        self.assertIn("b@m, c@m", messages[1])
        self.assertNotIn("a@m", messages[1])
        self.assertEqual(self.recorded_failures(), {"a@m": DAY.isoformat(), "b@m": DAY.isoformat(), "c@m": DAY.isoformat()})

    def test_a_budget_option_that_is_no_number_above_zero_takes_its_default_with_one_issue(self) -> None:
        for value in (0, -1, "30", True, None):
            with self.subTest(value=value):
                issues = self.run_connector(written_settings({"a@m": True}), {**OPTIONS, "plugin_install_seconds": value})
                self.assertEqual(len(issues), 1)
                self.assertIn(self.plugins.BUDGET_OPTION, issues.as_dicts()[0]["message"])
                self.assertIn("so its default applies", issues.as_dicts()[0]["message"])
                self.assertEqual(self.recorded_arguments(), ["plugin install a@m"])
                self.calls.unlink()

    def test_a_failed_plugin_is_not_tried_again_the_same_day_but_is_the_next_day(self) -> None:
        self.set_environment(FAKE_PROGRAM_FAIL="install a@m")
        first = self.run_connector(written_settings({"a@m": True, "b@m": True}))
        self.assertIn(self.plugins.NEXT_DAY_NOTE, first.as_dicts()[0]["message"])
        self.assertEqual(self.recorded_failures(), {"a@m": DAY.isoformat()})
        self.calls.unlink()
        same_day = self.run_connector(written_settings({"a@m": True, "b@m": True}))
        self.assertEqual(self.recorded_arguments(), ["plugin install b@m"])
        (found,) = same_day.as_dicts()
        self.assertIn("a@m", found["message"])
        self.calls.unlink()
        self.set_day(NEXT_DAY)
        self.run_connector(written_settings({"a@m": True}))
        self.assertEqual(self.recorded_arguments(), ["plugin install a@m"])
        self.assertEqual(self.recorded_failures(), {"a@m": NEXT_DAY.isoformat()})

    def test_a_failed_install_is_recorded_in_the_wired_folder_and_listed_in_the_wiring_log(self) -> None:
        self.set_environment(FAKE_PROGRAM_FAIL="install a@m")
        _issues, changes = self.wire(written_settings({"a@m": True}))
        path = self.plugins.failures_path(MODULE_KEY)
        self.assertEqual(self.recorded_failures(), {"a@m": DAY.isoformat()})
        self.assertIn(Change(ACTION_CREATE, path), changes)
        self.assertIn(path, read_log(self.wired / WIRING_LOG_FILE_NAME).file_paths())

    def test_unwiring_removes_the_record_of_failed_installs(self) -> None:
        self.set_environment(FAKE_PROGRAM_FAIL="install a@m")
        self.wire(written_settings({"a@m": True}))
        record = self.wired / self.plugins.failures_path(MODULE_KEY)
        self.assertTrue(record.exists())
        issues = Issues()
        unwire_wired_folders(self.profile, BRAND, issues)
        self.assertFalse(record.exists())
        self.assertEqual(issues.as_dicts(), [])

    def test_a_dry_run_keeps_the_record_as_it_is(self) -> None:
        self.set_environment(FAKE_PROGRAM_FAIL="install a@m")
        self.wire(written_settings({"a@m": True}))
        self.calls.unlink()
        self.set_day(NEXT_DAY)
        _issues, changes = self.wire(written_settings({"a@m": True}), dry_run=True)
        self.assertEqual(self.recorded_calls(), [])
        self.assertEqual([change for change in changes if change.path == self.plugins.failures_path(MODULE_KEY)], [])
        self.assertEqual(self.recorded_failures(), {"a@m": DAY.isoformat()})

    def test_a_record_is_dropped_when_the_plugin_installs_is_installed_or_is_no_longer_enabled(self) -> None:
        self.set_environment(FAKE_PROGRAM_FAIL="install")
        self.run_connector(written_settings({"a@m": True, "b@m": True, "c@m": True}))
        self.assertEqual(set(self.recorded_failures()), {"a@m", "b@m", "c@m"})
        self.set_environment(FAKE_PROGRAM_FAIL="")
        self.set_day(NEXT_DAY)
        self.mark_installed(["b@m"])
        issues, changes = self.wire(written_settings({"a@m": True, "b@m": True}))
        self.assertEqual(len(issues), 0)
        self.assertEqual(self.recorded_failures(), {})
        self.assertFalse((self.wired / self.plugins.failures_path(MODULE_KEY)).exists())
        self.assertIn(Change(ACTION_REMOVE, self.plugins.failures_path(MODULE_KEY)), changes)


if __name__ == "__main__":
    unittest.main()
