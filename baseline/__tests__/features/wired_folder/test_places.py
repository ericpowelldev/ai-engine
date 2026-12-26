"""Tests of the places file: writing it through the writer and reading it from the wired folder alone."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from baseline.file_names import LOCAL_FOLDER_NAME, MODULE_DATA_FOLDER_NAME, PLACES_PATH, SESSIONS_FOLDER_NAME, WIRING_LOG_PATH
from baseline.features.wired_folder.places import Places, PlacesError, places_of, read_places, write_places
from baseline.features.wired_folder.writer import Writer
from lib.__tests__.links import make_link
from lib.names.names import ENGINE_MODULE_PREFIX, path_key

# CORE - PLACES TESTS ---------------------------------------------------------------- #


class PlacesTest(unittest.TestCase):
    def setUp(self) -> None:
        self._temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self._temporary.cleanup)
        self.root = Path(self._temporary.name)
        self.folder = self.root / "wired"
        self.profile = self.root / "bakery"
        self.engine = self.root / "engine"

    def wire(self, places: Places) -> Writer:
        """Write the places file through a writer of the wired folder and finish the run."""
        writer = Writer(self.folder)
        write_places(writer.for_connector("baseline", "places"), places)
        writer.finish()
        return writer

    def test_the_places_come_from_the_profile_folder_and_the_entries_names(self) -> None:
        places = places_of(self.profile, self.engine, {"recipes": self.root / "mods" / "recipes"}, self.root / "cakes" / ".profile")
        self.assertEqual(places.profile_folder, str(self.profile))
        self.assertEqual(places.sessions_folder, str(self.profile / LOCAL_FOLDER_NAME / SESSIONS_FOLDER_NAME))
        self.assertEqual(places.module_data_folder, str(self.profile / LOCAL_FOLDER_NAME / MODULE_DATA_FOLDER_NAME))
        self.assertEqual(places.project_profile_folder, str(self.root / "cakes" / ".profile"))
        self.assertEqual(places.engine_root, str(self.engine))
        self.assertEqual(places.module_folders, {"recipes": str(self.root / "mods" / "recipes")})

    def test_what_is_written_is_what_is_read(self) -> None:
        places = places_of(self.profile, self.engine, {"a": self.root / "a", "b": self.root / "b"}, self.root / "cakes")
        self.wire(places)
        self.assertEqual(read_places(self.folder), places)

    def test_no_project_profile_is_none_and_stays_none(self) -> None:
        places = places_of(self.profile, self.engine, {})
        self.assertIsNone(places.project_profile_folder)
        self.wire(places)
        self.assertIsNone(read_places(self.folder).project_profile_folder)

    def test_the_file_is_a_logged_file_written_through_the_writer(self) -> None:
        self.wire(places_of(self.profile, self.engine, {}))
        self.assertEqual([item["path"] for item in json.loads((self.folder / WIRING_LOG_PATH).read_text())["files"]], [PLACES_PATH])

    def test_writing_it_again_unchanged_writes_nothing_and_changed_updates_it(self) -> None:
        places = places_of(self.profile, self.engine, {"a": self.root / "a"})
        self.wire(places)
        self.assertEqual(self.wire(places).changes, [])
        changed = places_of(self.profile, self.engine, {"a": self.root / "elsewhere"})
        self.assertEqual([(c.action, c.path) for c in self.wire(changed).changes], [("update", PLACES_PATH)])
        self.assertEqual(read_places(self.folder), changed)

    def test_a_file_of_the_user_at_the_places_name_is_left_alone(self) -> None:
        (self.folder / PLACES_PATH).parent.mkdir(parents=True)
        (self.folder / PLACES_PATH).write_text("mine")
        self.assertFalse(write_places(Writer(self.folder).for_connector("baseline", "places"), places_of(self.profile, self.engine, {})))
        self.assertEqual((self.folder / PLACES_PATH).read_text(), "mine")

    def test_a_missing_or_unusable_file_raises_a_places_error(self) -> None:
        with self.assertRaises(PlacesError):
            read_places(self.folder)
        (self.folder / PLACES_PATH).parent.mkdir(parents=True)
        target = self.folder / PLACES_PATH
        for text in ("not json", "[]", "{}", json.dumps({**places_of(self.profile, self.engine, {}).to_dict(), "module_folders": {"a": 1}}), json.dumps({**places_of(self.profile, self.engine, {}).to_dict(), "engine_root": 3}), json.dumps({**places_of(self.profile, self.engine, {"a": self.root / "a"}).to_dict(), "module_names": {"a": "../out"}})):
            target.write_text(text)
            with self.assertRaises(PlacesError, msg=text):
                read_places(self.folder)
        target.write_text(json.dumps({**places_of(self.profile, self.engine, {"a": self.root / "a"}).to_dict(), "module_data_folders": {}}))
        with self.assertRaises(PlacesError):
            read_places(self.folder)


class ModuleNamesAndDataTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.profile = self.root / "bakery"
        self.engine = self.root / "engine"
        self.data = self.profile / LOCAL_FOLDER_NAME / MODULE_DATA_FOLDER_NAME
        self.engine_till = self.folder("engine/modules/till")
        self.baseline = self.folder("engine/baseline")

    def folder(self, relative: str) -> Path:
        """Make a module's folder under the root."""
        folder = self.root / relative
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def places(self, *loaded: Path, launched: Optional[tuple] = None) -> Places:
        """Give the places of the loaded modules, with the modules named that are not a project's own when they are not the loaded ones."""
        return places_of(
            self.profile,
            self.engine,
            {path_key(folder): folder for folder in loaded},
            launched_folders=None if launched is None else {path_key(folder): folder for folder in launched},
        )

    def data_folder(self, places: Places, module: Path) -> Path:
        """Give the data folder of a module."""
        return places.data_folder(path_key(module))

    def test_an_engine_module_stands_beside_an_architects_module_of_its_folder_name(self) -> None:
        mine = self.folder("mine/till")
        places = self.places(self.baseline, self.engine_till, mine)
        names = [places.module_names[path_key(folder)] for folder in (self.baseline, self.engine_till, mine)]
        self.assertEqual(names, [f"{ENGINE_MODULE_PREFIX}baseline", f"{ENGINE_MODULE_PREFIX}till", "till"])
        self.assertEqual(self.data_folder(places, self.engine_till), self.data / f"{ENGINE_MODULE_PREFIX}till")
        self.assertEqual(self.data_folder(places, mine), self.data / "till")

    def test_an_engine_module_is_known_through_a_linked_modules_folder(self) -> None:
        linked = self.root / "linked"
        linked.mkdir()
        make_link(self.engine / "modules", linked / "modules")
        places = places_of(self.profile, linked, {path_key(self.engine_till): self.engine_till})
        self.assertEqual(places.module_names[path_key(self.engine_till)], f"{ENGINE_MODULE_PREFIX}till")

    def test_a_projects_module_has_its_key_as_its_data_folder(self) -> None:
        own = self.folder("cakes/.module")
        places = self.places(own, launched=())
        self.assertEqual(self.data_folder(places, own), self.data / path_key(own))
        self.assertEqual(places.module_names[path_key(own)], "module")

    def test_an_engine_module_that_a_project_adds_keeps_the_engines_data_folder(self) -> None:
        places = self.places(self.engine_till, launched=())
        self.assertEqual(self.data_folder(places, self.engine_till), self.data / f"{ENGINE_MODULE_PREFIX}till")

    def test_a_launched_module_keeps_its_data_folder_when_a_project_adds_one_of_its_folder_name(self) -> None:
        mine, theirs = self.folder("mine/oven"), self.folder("theirs/oven")
        places = self.places(mine, theirs, launched=(mine,))
        self.assertEqual(self.data_folder(places, mine), self.data / "oven")
        self.assertEqual(self.data_folder(places, theirs), self.data / path_key(theirs))

    def test_a_launched_modules_data_folder_stays_when_a_project_leaves_out_one_of_its_folder_name(self) -> None:
        mine, other = self.folder("mine/oven"), self.folder("other/oven")
        every = self.places(mine, other, launched=(mine, other))
        without = self.places(mine, launched=(mine, other))
        self.assertEqual(self.data_folder(without, mine), self.data_folder(every, mine))
        self.assertEqual(self.data_folder(without, mine), self.data / path_key(mine))

    def test_an_engine_module_that_is_not_loaded_has_its_data_folder_and_another_has_none(self) -> None:
        mine = self.folder("mine/engine-till")
        places = self.places(mine)
        self.assertEqual(self.data_folder(places, self.engine_till), self.data / f"{ENGINE_MODULE_PREFIX}till")
        self.assertEqual(self.data_folder(places, mine), self.data / path_key(mine))
        with self.assertRaises(PlacesError):
            self.data_folder(places, self.folder("mine/unlisted"))


if __name__ == "__main__":
    unittest.main()
