# Folders

The code of the baseline sits in one folder per mechanism. A path here is relative to the engine's folder.

- `baseline/scripts/`: the scripts that the entry script `engine.py` runs by their words (`scripts.md`).
- `baseline/profiles/`: reading a profile: its chain, its load order, its settings, and the profiles this machine knows (`profiles.md`).
- `baseline/modules/`: reading a module's `module.json` and checking the engine version it was written for.
- `baseline/content/`: gathering the content of each type from the loaded modules, and running the content steps (`content.md`).
- `baseline/contributions/`: collecting the procedures, the always-on text, and the content loaded on demand (`content.md`).
- `baseline/connectors/`: running the loaded modules' connectors for one brand through the phases of a wiring (`connectors.md`).
- `baseline/wired_folder/`: writing into a wired folder, with the wiring's log and the places file, and unwiring it (`wired-folder.md`).
- `baseline/launching/`: writing the launchers, giving the line for the desktop app, and setting the variables of a session (`launching.md`).
- `baseline/creating/`: creating a profile or a module from the engine's templates, and writing a project's `.profile/` (`creating.md`).
- `baseline/issues/`: collecting the wiring issues and warnings (`issues.md`).
- `baseline/file_names.py`: the names of the files and folders of the engine, a profile, and a module.
- `baseline/__tests__/` and `baseline/__fixtures__/`: the tests of the baseline and their fixtures, one folder per topic, mirroring the folders above. `baseline/__tests__/engine_test_helpers.py` has the helpers that the engine's tests share.
