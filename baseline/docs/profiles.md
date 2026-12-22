# Reading a profile

`baseline/features/profiles/` reads a profile into what a wiring needs, and reads and writes the list of known profiles. The engine's `docs/profiles.md` gives the files of a profile and its chain, and `docs/load-order-and-settings.md` the load order, the paths, the settings, the envs, the merging, and the issues of each.

## Resolving a profile

`resolve_profile_folder` of `baseline/features/profiles/resolve.py` is the one call that a script makes to read a profile. It takes the profile's folder, a project's profile folder or none, the engine's root, the home folder, a list of issues, and, by keyword, the environment that envs with no value are read from (`environ`, the process's environment when left out). It raises `ProfileFolderError` when the folder holds no `profile.json` or the engine's version file is unusable. Everything else that is wrong is a wiring issue, and the profile is still resolved.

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
| `key` | The module key, `path_key` of its folder (`lib/names/names.py`). It names the module everywhere in a wiring: its data folder, the wiring's log, the places file, and the import package of its code. Its folder in the wired folder has the module's name there (the engine's `docs/wiring.md`) |
| `folder` | Its folder, the resolved absolute path. Two folders are one module when their `real_path` is equal |
| `label` | The `name` of its `module.json`, or None. It keys nothing |
| `declaration` | Its `module.json` as read |
| `entry` | Its entry in the load order |
| `settings`, `setting_sources` | Its resolved settings, and the file each comes from |
| `features` | Each feature that its `module.json` lists, in that order, with whether it is on under this profile |

## The parts

- **Paths.** `resolve_path` of `baseline/features/profiles/profile_file.py` resolves every path that a profile's files state, the engine form by `ENGINE_PATH_PREFIX`. Links stay as they are. `path_text` of the same file writes a folder: in the engine form when its real path is inside the engine's folder, else relative to the folder of the file that states it.
- **`profile.json`.** `read_profile_file` of `baseline/features/profiles/profile_file.py` reads one. A missing `name` is the folder's name, or for a `.profile/` folder the name of the folder that holds it.
- **The chain.** `read_chain` of `baseline/features/profiles/chain.py` follows `extends` to `STOCK_PROFILE_FOLDER` of `baseline/file_names.py`. A project's profile is read alone.
- **The load order.** `resolve_load_order` lays each file over the list, and `baseline/features/profiles/load_order.py` reads and lays one file. An entry has the fields of `ENTRY_FIELDS`, and a field that is none of them is left alone.
- **The modules.** `load_modules` reads the `module.json` of each enabled entry (`baseline/features/modules/declaration.py`), and skips an entry that is off or whose `module.json` cannot be used, with its reason. `same_breaking` of `baseline/features/modules/engine_version.py` compares the engine versions.
- **Merging.** `lay_over` of `baseline/features/profiles/merge.py` is the one merge, used for settings and envs alike. It keeps the file that each leaf comes from.
- **The envs.** `read_envs_files` reads each file, of which it reads only `envs` and `secret_envs`, and `resolve_envs` merges them.

## The known profiles

`baseline/features/profiles/known.py` reads and writes the engine's `.local/profiles.json` (`KNOWN_PROFILES_FILE_NAME` of `baseline/file_names.py`), in the form `{ "profiles": [ { "path": "<absolute profile folder>" } ] }`. A profile's name is read from its `profile.json` where it is needed.

| Function | What it does |
|---|---|
| `read_known_profiles` | Reads every entry as stored and changes nothing. A missing list is empty, and an unusable one gives no profile and a line that says so. A module reads the known profiles with this function |
| `list_known_profiles` | Reads the list and removes each entry whose folder is gone, writing the list again with a line that names them |
| `add_known_profile` | Adds a profile by its folder. An entry with the same folder, however each path reaches it, stays where it stands, so the order of the list stays; another folder goes last. An unusable list is left as it is, with a line |
| `is_known_folder` | Tells whether a folder is one of the known profiles' folders, through links too |
