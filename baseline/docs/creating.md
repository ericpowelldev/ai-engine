# Creating

`baseline/creating/` creates a profile or a module in a named folder from the engine's templates, `templates/profile/` and `templates/module/`, and writes a project's `.profile/`. The engine's `docs/getting-started.md` and `docs/writing-a-module.md` give both calls from an architect's side.

Both calls take a required `--folder`: the folder to create in. Its parent must exist, and the folder must be missing or an empty folder. Every problem is found before anything is written, and each comes back as a text with nothing written. When writing fails part of the way, what was written is taken back: the folder when the call created it, else only what it wrote inside it.

## A profile

```
run.sh create-profile --folder <folder> --brand <brand> [<brand>...] [--name <name>] [--description <text>] [--extends <profile folder>]
```

`create_profile` of `baseline/creating/profile.py`:

1. checks the folder, the name, the brands, and the profile to extend. The name is the folder's name when `--name` is missing, and must be lowercase letters and digits joined by single hyphens and no other known profile's name. At least one brand is given, and each is a brand's name (`brand_problem` of `baseline/connectors/wiring_load.py`). The folder that `--extends` names holds a `profile.json`.
2. copies the files of `templates/profile/` into the folder, and writes its `profile.json` from the template's with the name and the brands set, the description when given, and `extends` as a path relative to the profile's folder (absolute when no relative path exists, as on another drive). Without `--description`, the template's description stays.
3. makes the profile ready: known, wired for each brand, and with its launchers (`launching.md`).

## A module

```
run.sh create-module --folder <folder> [--name <name>] [--profile <profile folder>]
```

`create_module` of `baseline/creating/module.py`:

1. checks the folder and the name, as a profile's, reads the engine's version from `version.json`, and, with `--profile`, reads that profile's `load-order.json`, which must not have an entry of the module's name. A profile with no load order gets one.
2. copies the files of `templates/module/` into the folder and creates its empty folders `content/`, `procedures/`, and `wiring/shared/` (`FOLDERS_TO_CREATE`).
3. writes its `module.json` from the template's: `name` and `engine_version` first, set to the module's name and the engine's version, then the template's other keys as they are. A template's own `engine_version` is replaced.
4. with `--profile`, appends an entry with the module's name and its folder as a path relative to the profile's folder to that profile's load order.

The module is then wired with the next wiring of the profile that loads it.

## A project's profile

`create_project_profile` of `baseline/creating/profile.py` writes a project's `.profile/` (`PROJECT_PROFILE_FOLDER_NAME` of `baseline/file_names.py`): a `profile.json` with a name and a description and no brand, and, when settings are given, a `module-config.json` with the settings of each module by its entry name. It wires nothing and makes no launcher, and raises `OSError` when a file cannot be written. A module's script that sets up a project calls it, then makes the `.profile/` known with `ready_profile` of `baseline/launching/ready.py`, so that a launcher started in the project picks it up (`launching.md`).
