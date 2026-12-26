"""Tests of the context a connector receives: its facts, the routed content, its options, the limits, the envs without secrets, its writer, the handoffs, the amender, and what each phase adds."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import dataclasses
import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.__tests__.engine_test_helpers import profile_parts, write_json
from baseline.features.wiring.session_context import SessionFacts, build_session_facts, context_for
from baseline.features.wiring.wiring_load import PHASE_HAND, PHASE_LAST, PHASE_MEASURE, PHASE_READ, PHASE_WRITE, PHASES
from baseline.features.content.entry import Entry
from baseline.features.issues.issues import Issues
from baseline.features.modules.engine_version import parse_version
from baseline.features.profiles.resolve import ResolvedProfile, resolve_profile
from baseline.features.wired_folder.places import places_of
from baseline.features.wired_folder.writer import PART_BODY, Load, Writer
from lib.names.names import path_key

# CONSTANTS ---------------------------------------------------------------- #

BRAND = "brandx"
ENGINE_VERSION = parse_version("1.0.0")
PLATFORM = "a-platform"

# CORE - SESSION CONTEXT TESTS ---------------------------------------------------------------- #


class SessionContextTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temp = tempfile.TemporaryDirectory()
        cls.root = os.path.abspath(cls._temp.name)
        cls.home = os.path.join(cls.root, "home")
        os.makedirs(cls.home)
        cls.stock = cls.folder("engine/profiles/stock")
        write_json(os.path.join(cls.stock, "profile.json"), {"name": "stock", "limits": {"general": {"cut_percent": 20, "exempt_skills": ["knead"]}}})
        cls.launched = cls.folder("profiles/bakery")
        for name in ("first", "second"):
            write_json(os.path.join(cls.folder(f"modules/{name}"), "module.json"), {"name": name, "options": {"rounding": {"to": 5}}})
        listed = [{"path": "../../modules/first"}, {"path": "../../modules/second", "options": {"rounding": {"to": 10}}}]
        write_json(os.path.join(cls.launched, "profile.json"), {**profile_parts(listed), "limits": {"general": {"cut_percent": 30}}})
        write_json(os.path.join(cls.launched, ".local", "env.json"), {"envs": {"REGION": "south"}, "secrets": {"KEY": "abc"}})
        cls.project = cls.folder("projects/shop/.profile")
        cls.first_key = path_key(os.path.join(cls.root, "modules", "first"))
        cls.second_key = path_key(os.path.join(cls.root, "modules", "second"))
        write_json(os.path.join(cls.project, "profile.json"), {})

    @classmethod
    def tearDownClass(cls) -> None:
        cls._temp.cleanup()

    @classmethod
    def folder(cls, relative: str) -> str:
        """Make a folder under the temporary root and give its path."""
        path = os.path.join(cls.root, *relative.split("/"))
        os.makedirs(path, exist_ok=True)
        return path

    def setUp(self) -> None:
        self.issues = Issues()
        self.wired = tempfile.TemporaryDirectory()
        self.addCleanup(self.wired.cleanup)
        self.writer = Writer(Path(self.wired.name), dry_run=True, brand=BRAND)

    def resolved(self, project: Optional[str] = None) -> ResolvedProfile:
        """Resolve the launched profile, with the project's profile laid over it when given."""
        resolved = resolve_profile(self.launched, project, self.stock, self.home, self.root, ENGINE_VERSION, Issues(), environ={})
        self.assertEqual([self.first_key, self.second_key], [module.key for module in resolved.modules])
        return resolved

    def facts(self, resolved: ResolvedProfile, amendments: tuple = (), content: Optional[dict] = None) -> SessionFacts:
        """Gather the facts of a wiring of the resolved profile, with the routed content when given."""
        places = places_of(Path(self.launched), Path(self.root), {module.key: Path(module.folder) for module in resolved.modules})
        return build_session_facts(resolved, places, os.path.join(self.root, "wired"), BRAND, PLATFORM, list(amendments), content or {}, self.issues)

    def test_the_routed_content_is_there_in_every_phase_as_a_copy(self) -> None:
        resolved = self.resolved()
        routed = {"notes": [Entry("bread", "first", {"body": "Bake {{SHOP}}."})]}
        facts = self.facts(resolved, content=routed)
        for phase in PHASES:
            context = context_for(facts, resolved.modules[1], "a-connector", phase, self.writer)
            self.assertEqual([(entry.name, entry.fields) for entry in context.content["notes"]], [("bread", {"body": "Bake {{SHOP}}."})])
        context.content["notes"][0].fields["body"] = "Changed."
        self.assertEqual(routed["notes"][0].fields["body"], "Bake {{SHOP}}.")
        with self.assertRaises(TypeError):
            context.content["notes"] = ()  # type: ignore[index]

    def test_the_facts_hold_no_module_settings(self) -> None:
        facts = self.facts(self.resolved())
        self.assertFalse(hasattr(facts, "settings_of"))
        self.assertNotIn("module_settings", [item.name for item in dataclasses.fields(facts)])

    def test_the_facts_of_the_session(self) -> None:
        resolved = self.resolved()
        context = context_for(self.facts(resolved), resolved.modules[0], "a-connector", PHASE_HAND, self.writer)
        self.assertEqual((self.first_key, "a-connector", PHASE_HAND), (context.module_key, context.connector, context.phase))
        self.assertEqual((resolved.profile.name, self.launched), (context.profile.name, context.profile.folder))
        self.assertIsNone(context.project_profile)
        self.assertEqual([(module.key, module.folder) for module in resolved.modules], [(module.key, module.folder) for module in context.modules])
        self.assertEqual((BRAND, PLATFORM), (context.brand, context.platform))
        self.assertEqual(resolved.modules[0].folder, context.places.module_folders[self.first_key])
        self.assertIs(self.issues, context.issues)

    def test_the_context_names_its_module_s_key_and_folder(self) -> None:
        resolved = self.resolved()
        module = resolved.modules[1]
        context = context_for(self.facts(resolved), module, "a-connector", PHASE_HAND, self.writer)
        self.assertEqual((context.module_key, context.module_folder), (module.key, module.folder))

    def test_the_project_profile_is_a_fact_when_one_is_laid_over(self) -> None:
        resolved = self.resolved(self.project)
        context = context_for(self.facts(resolved), resolved.modules[0], "a-connector", PHASE_HAND, self.writer)
        self.assertEqual((resolved.project_profile.name, self.project), (context.project_profile.name, context.project_profile.folder))

    def test_the_options_are_a_copy_of_the_module_own_resolved_settings(self) -> None:
        resolved = self.resolved()
        facts = self.facts(resolved)
        second = context_for(facts, resolved.modules[1], "a-connector", PHASE_HAND, self.writer)
        self.assertEqual(resolved.modules[1].settings, second.options)
        self.assertNotEqual(resolved.modules[0].settings, second.options)
        second.options["rounding"]["to"] = 0
        again = context_for(facts, resolved.modules[1], "a-connector", PHASE_HAND, self.writer)
        self.assertEqual(resolved.modules[1].settings, again.options)

    def test_the_option_defaults_are_a_copy_of_the_options_of_the_module_declaration(self) -> None:
        resolved = self.resolved()
        facts = self.facts(resolved)
        second = context_for(facts, resolved.modules[1], "a-connector", PHASE_HAND, self.writer)
        self.assertEqual(resolved.modules[1].declaration.options, second.option_defaults)
        second.option_defaults["rounding"]["to"] = 0
        again = context_for(facts, resolved.modules[1], "a-connector", PHASE_HAND, self.writer)
        self.assertEqual(resolved.modules[1].declaration.options, again.option_defaults)

    def test_the_limits_and_those_of_the_engines_own_profile_are_there_and_cannot_be_changed(self) -> None:
        resolved = self.resolved()
        context = context_for(self.facts(resolved), resolved.modules[0], "a-connector", PHASE_HAND, self.writer)
        own, stated = resolved.limit_defaults["general"]["cut_percent"], resolved.limits["general"]["cut_percent"]
        self.assertNotEqual(own, stated)
        self.assertEqual((context.limits["general"]["cut_percent"], context.limit_defaults["general"]["cut_percent"]), (stated, own))
        self.assertEqual(list(context.limits["general"]["exempt_skills"]), resolved.limits["general"]["exempt_skills"])
        for limits in (context.limits, context.limit_defaults):
            with self.assertRaises(TypeError):
                limits["general"]["cut_percent"] = 1  # type: ignore[index]
            with self.assertRaises(AttributeError):
                limits["general"]["exempt_skills"].append("fold")

    def test_the_envs_hold_no_secret_value_and_name_the_secrets(self) -> None:
        resolved = self.resolved()
        envs = context_for(self.facts(resolved), resolved.modules[0], "a-connector", PHASE_HAND, self.writer).envs
        self.assertEqual(resolved.envs.values["REGION"], envs.values["REGION"])
        self.assertNotIn("KEY", envs.values)
        self.assertTrue(envs.is_secret("KEY"))
        self.assertFalse(envs.is_secret("REGION"))
        with self.assertRaises(TypeError):
            envs.values["KEY"] = "abc"  # type: ignore[index]

    def test_the_writer_writes_for_the_connector_module_and_the_measure_phase_sees_the_loads(self) -> None:
        resolved = self.resolved()
        facts = self.facts(resolved)
        writing = context_for(facts, resolved.modules[1], "a-writer", PHASE_WRITE, self.writer)
        writing.writer.write("notes/body.md", "Some text.", Load("recipes", PART_BODY))
        self.assertEqual([{"path": "notes/body.md", "module": self.second_key, "connector": "a-writer"}], [{key: item[key] for key in ("path", "module", "connector")} for item in self.writer.log.files])
        measuring = context_for(facts, resolved.modules[0], "a-reader", PHASE_MEASURE, self.writer)
        self.assertEqual(self.writer.measured_loads(), list(measuring.measured_loads))
        self.assertEqual(self.second_key, measuring.measured_loads[0].module)

    def test_the_texts_are_there_in_the_write_phase_only_and_the_loads_in_the_measure_phase_only(self) -> None:
        resolved = self.resolved()
        facts = self.facts(resolved)
        texts = object()
        for phase in PHASES:
            context = context_for(facts, resolved.modules[0], "a-connector", phase, self.writer, texts)
            self.assertEqual(phase == PHASE_WRITE, context.texts is texts)
            self.assertEqual(phase == PHASE_MEASURE, context.measured_loads is not None)

    def test_the_handoffs_carry_values_between_modules(self) -> None:
        resolved = self.resolved()
        facts = self.facts(resolved)
        handing = context_for(facts, resolved.modules[0], "a-hander", PHASE_HAND, self.writer)
        handing.handoffs.hand("a-form", {"value": 1})
        later = context_for(facts, resolved.modules[1], "a-hander", PHASE_HAND, self.writer)
        later.handoffs.hand("a-form", {"value": 3})
        reading = context_for(facts, resolved.modules[1], "a-reader", PHASE_READ, self.writer)
        self.assertEqual([{"value": 1}, {"value": 3}], reading.handoffs.get("a-form"))
    def test_a_module_reads_each_value_with_the_module_that_handed_it(self) -> None:
        resolved = self.resolved()
        facts = self.facts(resolved)
        context_for(facts, resolved.modules[1], "a-hander", PHASE_HAND, self.writer).handoffs.hand("a-form", 1)
        context_for(facts, resolved.modules[0], "a-hander", PHASE_HAND, self.writer).handoffs.hand("a-form", 2)
        reading = context_for(facts, resolved.modules[0], "a-reader", PHASE_LAST, self.writer)
        self.assertEqual([(1, self.second_key), (2, self.first_key)], reading.handoffs.get_with_modules("a-form"))

    def test_an_amendment_applies_only_from_a_later_module_and_an_earlier_one_passes_silently(self) -> None:
        amendments = (("a-part", lambda value: value + ["first"], self.first_key), ("a-part", lambda value: value + ["second"], self.second_key))
        resolved = self.resolved()
        facts = self.facts(resolved, amendments)
        declaring_first = context_for(facts, resolved.modules[0], "a-connector", PHASE_HAND, self.writer)
        self.assertEqual(["second"], declaring_first.amender.amend("a-part", []))
        self.assertEqual(0, len(self.issues))
        declaring_second = context_for(facts, resolved.modules[1], "a-connector", PHASE_HAND, self.writer)
        self.assertEqual([], declaring_second.amender.amend("a-part", []))

    def test_a_failing_or_wrong_shaped_amendment_keeps_the_value_and_an_undeclared_part_gives_no_issue(self) -> None:
        def fail(value):
            """Raise, as an amendment check that fails."""
            raise RuntimeError("broken")

        amendments = (("a-part", fail, self.second_key), ("a-part", lambda value: "not a list", self.second_key), ("no-part", lambda value: value, self.second_key))
        resolved = self.resolved()
        facts = self.facts(resolved, amendments)
        context = context_for(facts, resolved.modules[0], "a-connector", PHASE_HAND, self.writer)
        context.amender.declare("a-part", lambda value: "" if isinstance(value, list) else "not a list")
        original = ["kept"]
        self.assertEqual(["kept"], context.amender.amend("a-part", original))
        self.assertEqual(2, len(self.issues))
        self.assertFalse(any("no-part" in issue.message for issue in self.issues))


# EXECUTE ---------------------------------------------------------------- #

if __name__ == "__main__":
    unittest.main()
