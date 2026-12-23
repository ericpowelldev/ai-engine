# Reading a profile

`baseline/features/profiles/` reads a profile into what a wiring needs, and reads and writes the list of known profiles. The engine's `docs/profiles.md` gives the files of a profile and its chain, and `docs/load-order-and-settings.md` the names, the load order, the configuration, the envs, the order of resolution, the merging, and the issues.

## Resolving a profile

`resolve_profile_folder` of `baseline/features/profiles/resolve.py` is the one call that a script makes to read a profile. It takes the profile's folder, a project's profile folder or none, the engine's root, the home folder, a list of issues, and, by keyword, the real environment (`environ`). It raises `ProfileFolderError` when the folder holds no `profile.json` or the engine's version file is unusable. Everything else that is wrong is a wiring issue, and the profile is still resolved.

It gives the resolved profile:

- the launched profile's `profile.json` as read, the chain with the engine's own profile first, and the project's profile laid over it, when there is one.
- the load order, and the modules that load, in order, each with its settings, its features, and the file that each value comes from.
- the entry of every module that the profiles name, loaded or not, with the file that names it first.
- each module that does not load, with the file that decides it and the reason.
- the envs, the file each value comes from, the names of the secret ones, and the env files that were read.

The name and description of each profile it gives are filled. `read_named_profile` of the same file gives a launched profile under the name that resolving it gives. `baseline/features/profiles/named_envs.py` lists the envs that a resolved profile names, and those that are not set.

A module's key is `path_key` of its folder (`lib/names/names.py`). It names the module everywhere in a wiring: the wiring's log, the places file, and the import package of its code. Its folder in the wired folder and its data folder have the module's name (the engine's `docs/modules.md`). The label is the `name` of its `module.json`, and keys nothing. A short name of a `profile.json` is turned into a folder when the profile is read, so nothing after that knows it.

## The parts

The resolution runs in the order that the engine's `docs/load-order-and-settings.md` gives (*The order of resolution*).

- **Paths.** `resolve_path` of `baseline/features/profiles/profile_file.py` resolves every path that a profile states, the engine form by `ENGINE_PATH_PREFIX`. Links stay as they are. `path_text` of the same file writes a folder: in the engine form when its real path is inside the engine's folder, else relative to the folder given.
- **`profile.json`.** `read_profile_file` of `baseline/features/profiles/profile_file.py` reads one. A missing `name` is the folder's name, or for a `.profile/` folder the name of the folder that holds it.
- **The chain.** `read_chain` of `baseline/features/profiles/chain.py` follows `extends` to the engine's own profile (`baseline/file_names.py` gives its folder). An env in `extends` is filled from the envs of the profiles read so far. A project's profile is read alone, and its `extends` is never followed.
- **The load order.** Each profile's `load_order` is laid over the order beneath it, which starts with the baseline, and names become folders.
- **The modules.** `baseline/features/modules/declaration.py` reads the `module.json` of each module that is on. One that is off or cannot be used does not load, with its reason. `same_breaking` of `baseline/features/modules/engine_version.py` compares the engine versions.
- **Merging.** `lay_over` of `baseline/features/profiles/merge.py` is the one merge, used for configuration and envs alike. It keeps the file that each leaf comes from.
- **The envs.** The `.local/env.json` of each folder is read and merged, the real environment fills what is not set or empty, and each value keeps its type until a script gets it as text. A variable that `ENGINE_FILE_ENVS` names (`launching.md`) is no part of the real environment.

## The known profiles

`baseline/features/profiles/known.py` reads and writes the engine's `.local/profiles.json` (`KNOWN_PROFILES_FILE_NAME` of `baseline/file_names.py`), in the form `{ "profiles": [ { "path": "<absolute profile folder>" } ] }`. A profile's name is read from its `profile.json` where it is needed.

| Function | What it does |
|---|---|
| `read_known_profiles` | Reads every entry as stored and changes nothing. A missing list is empty, and an unusable one gives no profile and a line that says so. A module reads the known profiles with this function |
| `list_known_profiles` | Reads the list and removes each entry whose folder is gone, writing the list again with a line that names them |
| `add_known_profile` | Adds a profile by its folder. An entry with the same folder, however each path reaches it, stays where it stands, so the order of the list stays; another folder goes last. An unusable list is left as it is, with a line |
| `is_known_folder` | Tells whether a folder is one of the known profiles' folders, through links too |
