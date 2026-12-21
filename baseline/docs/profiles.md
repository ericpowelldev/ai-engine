# Reading a profile

`baseline/profiles/` reads a profile into what a wiring needs: the chain of profiles, the load order, the loaded modules with their resolved settings, and the envs. It also reads and writes the engine's list of known profiles. The engine's `docs/profiles.md` and `docs/load-order-and-settings.md` give the files of a profile and their fields from an architect's side; this document gives how the code reads them.

## Resolving a profile

`resolve_profile_folder` of `baseline/profiles/resolve.py` is the one call that a script makes to read a profile. It takes the profile's folder, a project's profile folder or none, the engine's root, the home folder, a list of issues, and, by keyword, the environment that envs with no value are read from (`environ`, the process's environment when left out). It raises `ProfileFolderError` when the folder holds no `profile.json` or the engine's version file is unusable. Everything else that is wrong is a wiring issue, and the profile is still resolved.

It gives a `ResolvedProfile`:

| Field | What it is |
|---|---|
| `profile` | The launched profile's `profile.json` as read |
| `chain` | Each profile of the chain, the engine's own profile first and the launched profile last |
| `project_profile` | The project's profile laid over it, or None |
| `entries` | The resolved load order, each entry with its `path`, `enabled`, the layers of its `options`, and the file each of its fields comes from |
| `modules` | The modules that load, in load order |
| `skipped` | Each entry that does not load, with its path, the file that decides it, and the reason |
| `envs` | The envs, the file each value comes from, and the names of the secret ones |

Each loaded module is a `LoadedModule`:

| Field | What it is |
|---|---|
| `key` | The module key, `path_key` of its folder (`lib/names/names.py`). It names the module everywhere in a wiring: its data folder, its wired files, and the import package of its wiring (`wired-folder.md`) |
| `folder` | Its folder, the resolved absolute path. Two folders are one module when their `real_path` is equal |
| `label` | The `name` of its `module.json`, or None. It is shown beside the folder in messages (`issues.md`) and keys nothing |
| `declaration` | Its `module.json` as read |
| `entry` | Its entry in the load order |
| `settings` | Its resolved settings |
| `setting_sources` | The file each setting comes from |

## A path

`resolve_path` of `baseline/profiles/profile_file.py` resolves every path that a profile's files state, in one of four forms:

| Form | Resolved |
|---|---|
| Relative, such as `../modules/recipes` | From the folder of the file that states it |
| Absolute | As it is written |
| Home, starting with `~/` | From the home folder |
| Engine, starting with `ENGINE_PATH_PREFIX` | From the engine's root, the rest of the path written with `/` |

Links stay as they are. `path_text` of the same file writes a folder in these forms: in the engine form when its real path is inside the engine's folder, else relative to the folder of the file that states it.

## The chain

`read_chain` of `baseline/profiles/chain.py` follows `extends` from the launched profile to the engine's own profile, `STOCK_PROFILE_FOLDER` of `baseline/file_names.py`. A profile that cannot be read, or an `extends` back to a profile already in the chain, ends the chain there with a warning, and the engine's own profile still comes first. A project's profile is read alone: its `extends` is never followed while it is laid over a launched profile.

`read_profile_file` of `baseline/profiles/profile_file.py` reads one `profile.json`. A missing `name` is the folder's name, or for a `.profile/` folder the name of the folder that holds it. A part of the wrong form is a warning and is left out. A path in `extends` is resolved by `resolve_path`.

## The load order

`resolve_load_order` lays each profile's `load-order.json`, then its `.local/load-order.json`, over the list it inherits, from the engine's own profile to the launched one, and the project's profile last. Within a file, entries apply in the order written. `baseline/profiles/load_order.py` reads one file and lays it over the list.

An entry has the fields of `ENTRY_FIELDS`: `path` (required), `enabled`, `options`, `after`, `before`, and `remove`. Beside the list, `inherit` is the one other field. Each path is resolved by `resolve_path` from the folder of the file that states it, and is matched against the list by `real_path`. A field the entry does not know is left alone.

- An entry without a `path` is skipped with an issue.
- An entry whose path reaches the folder of a module in the list is laid over that module's entry: a stated `enabled` replaces, `options` is laid over the entry's options by `lay_over`, and a stated `after` or `before` moves it. When the earlier entry for that folder came from the same file, an issue says the path is listed twice in that file.
- An entry whose path reaches no listed folder introduces a module when that folder holds a `module.json`, else it is skipped with an issue. It goes right after its `after` target or right before its `before` target, or to the end.
- An `after` or `before` that names a path the list lacks, or the entry itself, sends the entry to the end with an issue. With both stated, `before` is ignored with an issue.
- `remove: true` takes out the module whose folder the path reaches. When none does, nothing happens.
- `inherit: false` starts from an empty list. In any file after the engine's own profile, the paths of the engine's own profile that such a list lacks are named in one warning.

`load_modules` then reads the `module.json` of each enabled entry (`baseline/modules/declaration.py`). An entry that is off, or whose `module.json` cannot be used, is skipped with its reason. A module written for another breaking version of the engine still loads, with a warning (`same_breaking` of `baseline/modules/engine_version.py`).

## Settings and envs

A module's settings are the `options` of its `module.json` as the defaults, then the `options` of each entry that reaches its folder, laid over them in the order the files apply. A secret option value goes in the profile's `.local/load-order.json`. A setting that is no option of the module is a warning that names the module's folder with its label.

`read_envs_files` reads each profile's `envs.json`, then its `.local/envs.json`, along the chain from the engine's own profile, and the project's profile last. Each holds only `envs`, an object that maps an env's name to its text, and `secret_envs`, a list of the names that are secret. Any other part of the file is not read.

`lay_over` of `baseline/profiles/merge.py` is the one merge, used for settings and envs alike:

- An object joins an object key by key, at any depth.
- A list, an empty one too, and any other value replace what is there.
- `null`, an empty text, and an empty object never replace a value that is there.
- The file that each leaf comes from is kept, so a script can say where a setting comes from.

`resolve_envs` merges the `envs` of every file in order. An env that no file gives a value takes the variable of that name in the environment given. `secret_envs` of every file, shared or local, are joined: a name that any file calls secret is secret. A `secret_envs` that is no list of texts makes every env secret, with a warning. A secret whose value a shared file states is a warning. The values of secret envs never reach a connector (`connectors.md`); the scripts that `engine.py run` starts receive them (`scripts.md`).

## The known profiles

`baseline/profiles/known.py` reads and writes the engine's `.local/profiles.json` (`KNOWN_PROFILES_FILE_NAME` of `baseline/file_names.py`): the absolute folder of each profile that this machine knows, in the form `{ "profiles": [ { "path": "<absolute profile folder>" } ] }`. Each entry is a `KnownProfile` with its `path`. A profile's name is read from its `profile.json` where it is needed.

| Function | What it does |
|---|---|
| `read_known_profiles` | Reads every entry as stored and changes nothing. A missing list is empty, and an unusable one gives no profile and a line that says so. A module reads the known profiles with this function |
| `list_known_profiles` | Reads the list and removes each entry whose folder is gone, writing the list again with a line that names them |
| `add_known_profile` | Adds a profile by its folder. An entry with the same folder, however each path reaches it, stays where it stands, so the order of the list stays; another folder goes last. An unusable list is left as it is, with a line |
| `is_known_folder` | Tells whether a folder is one of the known profiles' folders, through links too |

The record of the launchers is read and written by `read_record` and `write_record` of `baseline/launching/launchers.py` (`launching.md`).
