# Creating

`baseline/creating/` creates a profile or a module in a named folder from the engine's templates, `templates/profile/` and `templates/module/`, and writes a project's `.profile/`. The engine's `docs/getting-started.md` and `docs/writing-a-module.md` give both calls from an architect's side.

Both calls require `--folder`, the folder to create in, and `--name`, both from the architect. The folder's parent must exist, and the folder must be missing or an empty folder. No call refuses a name that another profile or module has. Every problem is found before anything is written, and each comes back as a text with nothing written. When writing fails part of the way, what was written is taken back: the folder when the call created it, else only what it wrote inside it.

## A profile

```
engine.py create-profile --folder <folder> --name <name> --brand <brand> [<brand>...] [--description <text>] [--extends <profile folder>]
```

`create_profile` of `baseline/creating/profile.py`:

1. checks the folder, the name, the brands, and the profile to extend. The name builds the profile's launchers' names, so it is lowercase letters and digits joined by single hyphens. At least one brand is given, and each is a brand's name (`brand_problem` of `baseline/connectors/wiring_load.py`). The folder that `--extends` names holds a `profile.json`.
2. copies the files of `templates/profile/` into the folder, and writes its `profile.json` from the template's with the name and the brands set, the description when given, and `extends` written by `path_text` (`profiles.md`). Without `--description`, the template's description stays.
3. makes the profile ready: known, wired for each brand, and with its launchers (`launching.md`). When a profile known before it would have the same launcher name, the profile is still created and gets no launcher of that name.

## A module

```
engine.py create-module --folder <folder> --name <name> [--profile <profile folder>]
```

`create_module` of `baseline/creating/module.py`:

1. checks the folder, reads the engine's version from `version.json`, and, with `--profile`, reads that profile's `load-order.json`, which must not have an entry whose path reaches the module's folder. A profile with no load order gets one.
2. copies the files of `templates/module/` into the folder and creates its empty folders `content/`, `procedures/`, and `wiring/shared/` (`FOLDERS_TO_CREATE`).
3. writes its `module.json` from the template's: `name` and `engine_version` first, set to the name given, which is the module's label (`profiles.md`), and the engine's version, then the template's other keys as they are. A template's own `engine_version` is replaced.
4. with `--profile`, appends to that profile's load order an entry with the module's folder as its `path`, written by `path_text`.

The module is then wired with the next wiring of the profile that loads it.

## A project's profile

`create_project_profile` of `baseline/creating/profile.py` writes a project's `.profile/` (`PROJECT_PROFILE_FOLDER_NAME` of `baseline/file_names.py`): a `profile.json` with a name and a description and no brand, and, when entries are given, a `load-order.json` with those entries. It wires nothing and makes no launcher, and raises `OSError` when a file cannot be written. A module's script that sets up a project calls it, then makes the `.profile/` known with `ready_profile` of `baseline/launching/ready.py`, so that a launcher started in the project picks it up (`launching.md`).
